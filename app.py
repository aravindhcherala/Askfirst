import os
from datetime import datetime
from typing import List, Optional

import openai
from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel
from sqlalchemy import desc
from sqlalchemy.orm import Session

from database import Message, Thread, get_db, init_db

app = FastAPI(title="AskFirst Chat API")
init_db()

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY")
OPENAI_API_BASE = os.environ.get("OPENAI_API_BASE")
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")

if not OPENAI_API_KEY and OPENROUTER_API_KEY:
    OPENAI_API_KEY = OPENROUTER_API_KEY
    OPENAI_API_BASE = OPENAI_API_BASE or "https://api.openrouter.ai/v1"

if OPENAI_API_BASE:
    openai.api_base = OPENAI_API_BASE

openai.api_key = OPENAI_API_KEY


class ThreadCreate(BaseModel):
    title: str


class ThreadRead(BaseModel):
    id: int
    title: str
    created_at: datetime
    last_message_at: Optional[datetime]

    class Config:
        orm_mode = True


class MessageRead(BaseModel):
    id: int
    thread_id: int
    role: str
    content: str
    created_at: datetime

    class Config:
        orm_mode = True


class ChatRequest(BaseModel):
    thread_id: int
    content: str


class ChatResponse(BaseModel):
    thread_id: int
    assistant: str
    message_id: int


def build_prompt(db: Session) -> List[dict]:
    all_messages = db.query(Message).order_by(Message.created_at).all()
    prompt = [
        {
            "role": "system",
            "content": (
                "You are AskFirst, a helpful AI assistant that remembers previous conversations across threads. "
                "Keep answers friendly, concise, and relevant to the user's history."
            ),
        }
    ]
    for msg in all_messages:
        prompt.append({"role": msg.role, "content": msg.content})
    return prompt


def create_assistant_reply(history: List[dict]) -> str:
    if not OPENAI_API_KEY:
        raise HTTPException(
            status_code=500,
            detail="AI provider API key is not configured. Set OPENAI_API_KEY or OPENROUTER_API_KEY.",
        )

    response = openai.ChatCompletion.create(
        model=OPENAI_MODEL,
        messages=history,
        temperature=0.3,
        max_tokens=800,
    )
    assistant_text = response.choices[0].message.content.strip()
    return assistant_text


@app.get("/threads", response_model=List[ThreadRead])
def list_threads(db: Session = Depends(get_db)):
    threads = db.query(Thread).order_by(desc(Thread.created_at)).all()
    result = []
    for thread in threads:
        last_message = db.query(Message).filter(Message.thread_id == thread.id).order_by(desc(Message.created_at)).first()
        result.append(
            ThreadRead(
                id=thread.id,
                title=thread.title,
                created_at=thread.created_at,
                last_message_at=last_message.created_at if last_message else thread.created_at,
            )
        )
    return result


@app.post("/threads", response_model=ThreadRead)
def create_thread(thread_in: ThreadCreate, db: Session = Depends(get_db)):
    thread = Thread(title=thread_in.title)
    db.add(thread)
    db.commit()
    db.refresh(thread)
    return ThreadRead(id=thread.id, title=thread.title, created_at=thread.created_at, last_message_at=thread.created_at)


@app.get("/threads/{thread_id}/messages", response_model=List[MessageRead])
def get_thread_messages(thread_id: int, db: Session = Depends(get_db)):
    thread = db.query(Thread).filter(Thread.id == thread_id).first()
    if not thread:
        raise HTTPException(status_code=404, detail="Thread not found.")
    messages = db.query(Message).filter(Message.thread_id == thread_id).order_by(Message.created_at).all()
    return messages


@app.post("/chat", response_model=ChatResponse)
def send_message(payload: ChatRequest, db: Session = Depends(get_db)):
    thread = db.query(Thread).filter(Thread.id == payload.thread_id).first()
    if not thread:
        raise HTTPException(status_code=404, detail="Thread not found.")

    user_message = Message(thread_id=payload.thread_id, role="user", content=payload.content)
    db.add(user_message)
    db.commit()
    db.refresh(user_message)

    history = build_prompt(db)
    assistant_text = create_assistant_reply(history)

    assistant_message = Message(thread_id=payload.thread_id, role="assistant", content=assistant_text)
    db.add(assistant_message)
    db.commit()
    db.refresh(assistant_message)

    return ChatResponse(thread_id=payload.thread_id, assistant=assistant_text, message_id=assistant_message.id)
