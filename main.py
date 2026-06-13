import os
from typing import Any, Dict, List

import requests
import streamlit as st

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")


def fetch_threads() -> List[Dict[str, Any]]:
    response = requests.get(f"{BACKEND_URL}/threads", timeout=15)
    response.raise_for_status()
    return response.json()


def fetch_messages(thread_id: int) -> List[Dict[str, Any]]:
    response = requests.get(f"{BACKEND_URL}/threads/{thread_id}/messages", timeout=15)
    response.raise_for_status()
    return response.json()


def create_thread(title: str) -> Dict[str, Any]:
    response = requests.post(f"{BACKEND_URL}/threads", json={"title": title}, timeout=15)
    response.raise_for_status()
    return response.json()


def send_message(thread_id: int, content: str) -> Dict[str, Any]:
    response = requests.post(
        f"{BACKEND_URL}/chat",
        json={"thread_id": thread_id, "content": content},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def ensure_default_thread() -> None:
    if "threads" not in st.session_state or not st.session_state.threads:
        st.session_state.threads = fetch_threads()
    if not st.session_state.threads:
        thread = create_thread("General")
        st.session_state.threads = [thread]
        st.session_state.selected_thread_id = thread["id"]


st.set_page_config(page_title="AskFirst AI Chat", page_icon="🤖", layout="wide")
st.title("AskFirst — AI Chat")
st.markdown(
    "A Streamlit frontend + FastAPI backend demo. Create multiple threads, switch context, and keep universal memory in the AI." 
)

if "selected_thread_id" not in st.session_state:
    st.session_state.selected_thread_id = None

if "messages" not in st.session_state:
    st.session_state.messages = []

if "threads" not in st.session_state:
    st.session_state.threads = []

try:
    ensure_default_thread()
except Exception as error:
    st.error(f"Backend connection failed: {error}")
    st.stop()

thread_options = [f"{thread['title']} (#{thread['id']})" for thread in st.session_state.threads]
thread_ids = [thread["id"] for thread in st.session_state.threads]
selected_index = 0
if st.session_state.selected_thread_id in thread_ids:
    selected_index = thread_ids.index(st.session_state.selected_thread_id)
selected_label = st.sidebar.selectbox("Choose a thread", thread_options, index=selected_index)
selected_id = thread_ids[thread_options.index(selected_label)]

if selected_id != st.session_state.selected_thread_id:
    st.session_state.selected_thread_id = selected_id
    try:
        st.session_state.messages = fetch_messages(selected_id)
    except Exception as error:
        st.error(f"Failed to load thread messages: {error}")
        st.stop()

with st.sidebar.expander("Create a new thread"):
    new_title = st.text_input("Thread title", value="New thread")
    if st.button("Create thread"):
        if new_title.strip():
            try:
                thread = create_thread(new_title.strip())
                st.session_state.threads.insert(0, thread)
                st.session_state.selected_thread_id = thread["id"]
                st.session_state.messages = []
                st.experimental_rerun()
            except Exception as error:
                st.error(f"Could not create thread: {error}")
        else:
            st.warning("Please enter a thread title.")

if st.sidebar.button("Refresh threads"):
    try:
        st.session_state.threads = fetch_threads()
        st.session_state.messages = fetch_messages(st.session_state.selected_thread_id)
        st.experimental_rerun()
    except Exception as error:
        st.error(f"Refresh failed: {error}")

st.subheader(f"Thread: {selected_label}")

if not st.session_state.messages:
    try:
        st.session_state.messages = fetch_messages(st.session_state.selected_thread_id)
    except Exception as error:
        st.error(f"Failed to fetch messages: {error}")

for message in st.session_state.messages:
    if message["role"] == "user":
        st.chat_message("user").write(message["content"])
    else:
        st.chat_message("assistant").write(message["content"])

prompt = st.chat_input("Send a message...")
if prompt:
    try:
        result = send_message(st.session_state.selected_thread_id, prompt)
        st.session_state.messages.append({
            "id": -1,
            "thread_id": st.session_state.selected_thread_id,
            "role": "user",
            "content": prompt,
            "created_at": None,
        })
        st.session_state.messages.append({
            "id": result["message_id"],
            "thread_id": st.session_state.selected_thread_id,
            "role": "assistant",
            "content": result["assistant"],
            "created_at": None,
        })
        st.experimental_rerun()
    except Exception as error:
        st.error(f"Message send failed: {error}")
