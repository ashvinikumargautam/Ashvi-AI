# VoxAgent-AI

A voice-enabled AI agent with a planner/executor architecture, tool use (weather, files, web search), long-term memory (Mem0), MongoDB persistence, and a React frontend.

## Structure

```
frontend/   React app (chat UI, voice button, tool activity)
backend/    FastAPI app (agent, tools, memory, database, voice, auth)
```

## Backend setup

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then fill in your keys
uvicorn app.main:app --reload
```

## Frontend setup

```bash
cd frontend
npm create vite@latest . -- --template react
npm install
npm run dev
```

## Environment variables

See `backend/.env` for the full list (LLM key, MongoDB URI, Mem0 key, JWT secret).

## backend envioronment

ashvibackend\Scripts\Activate.ps1