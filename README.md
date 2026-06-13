# AskFirst AI Chat

A mini AI chat app with a Streamlit frontend, FastAPI backend, and SQLite database.

## Files

- `main.py` — Streamlit frontend
- `app.py` — FastAPI backend
- `database.py` — SQLite models and session management
- `requirements.txt` — Python dependencies
- `.env.example` — environment variable example

## Setup

1. Create a virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Install dependencies

```powershell
pip install -r requirements.txt
```

3. Copy environment example

```powershell
copy .env.example .env
```

4. Fill in `OPENROUTER_API_KEY` in `.env` if you do not have an OpenAI API key.
   If you do have an OpenAI key, you may set `OPENAI_API_KEY` instead.

5. If using OpenRouter, confirm `OPENAI_API_BASE=https://api.openrouter.ai/v1` is set in `.env`.

## Run

Start the FastAPI backend:

```powershell
uvicorn app:app --reload
```

Start the Streamlit frontend in a separate terminal:

```powershell
streamlit run main.py
```

Then open the Streamlit app in your browser.
