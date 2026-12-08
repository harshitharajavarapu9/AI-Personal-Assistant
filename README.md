# AI Personal Assistant

An AI-assisted productivity app built with Python, FastAPI, SQLite and Streamlit. It helps users create and manage tasks, calculate priorities, view due reminders and generate daily summaries.

## Features

- Create, view, update and delete tasks
- Automatic priority suggestions based on importance and due date
- Mark tasks complete or reopen them
- Due-today and overdue reminders
- Daily productivity metrics and chart
- Optional LLM-powered daily summary (OpenAI API); works with a local fallback if no API key is configured

## Technology

Python 3.12+, FastAPI, SQLite, Streamlit, Pandas, Plotly, Requests and optional OpenAI API.

## Setup on Windows

Open Anaconda Prompt or the VS Code terminal after activating your Python environment.

```powershell
python -m pip install -r requirements.txt
```

## Run the backend

From the project root:

```powershell
uvicorn backend.main:app --reload
```

API documentation: http://127.0.0.1:8000/docs

## Run the frontend

Open a second terminal, activate the same environment, then run from the project root:

```powershell
streamlit run frontend/app.py
```

The dashboard opens in your browser, usually at http://localhost:8501.

## Optional AI setup

Copy `.env.example` values into `.env` and add your own `OPENAI_API_KEY`. Keep `.env` private; it is excluded from Git. Without a key, the app uses a simple local summary.

## Run tests

```powershell
python -m pytest
```

## Database

SQLite database `assistant.db` is created automatically in the project root when the backend first accesses it.

## GitHub checklist

- Do not upload `.env`, API keys, virtual environments or database files.
- Keep `.env.example` so others know which environment variables are supported.
- Add screenshots of the running dashboard before publishing.
- Update this README as features are added.

## Future enhancements

Calendar integration, recurring tasks, voice input, habit tracking, user accounts and scheduled email notifications.
