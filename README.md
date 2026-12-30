# Ashvi-AI

A voice-enabled AI agent with a planner/executor architecture, tool use (weather, local files, web search placeholder), long-term memory (Mem0), MongoDB persistence, Neo4j dependency impact graphs, OpenAI token usage analytics, and a React + Vite frontend.

## Structure

```
frontend/   React + Vite app (chat UI, voice, usage dashboard, impact graph)
backend/    FastAPI app (auth, agent, tools, memory, Neo4j, usage tracking)
render.yaml Render Blueprint for free-tier backend deployment
```

## Local Setup

### Backend

```bash
cd backend
python -m venv venv
# Linux/macOS: source venv/bin/activate
# Windows:     venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env   # then fill in your keys
uvicorn app.main:app --reload
```

### Frontend

```bash
cd frontend
cp .env.example .env   # defaults to http://127.0.0.1:8000
npm install
npm run dev
```

## Free Hosting Guide (Vercel + Render Free)

### 1. Deploy Backend on Render (Free, no credit card)
1. Push this repo to GitHub.
2. In Render, click **New + → Blueprint** and select this repository (it reads `render.yaml`).
   *(Or create a Web Service manually with Root Directory `backend`, Build Command `pip install -r requirements.txt`, Start Command `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, Health Check Path `/health`.)*
3. Fill in the required environment variables in the Render dashboard (`MONGODB_URI`, `OPENAI_API_KEY`, `FRONTEND_URL`, and optionally `NEO4J_*`, `MEM0_API_KEY`, `WEATHER_API_KEY`, and `RESEND_API_KEY` or `BREVO_API_KEY`).
4. Note your Render backend URL (e.g. `https://ashvi-ai-backend.onrender.com`).

### 2. Deploy Frontend on Vercel (Free)
1. In Vercel, import the same GitHub repository.
2. Set **Root Directory** to `frontend` (Framework: **Vite**).
3. Add environment variable:
   - `VITE_API_URL` = your Render backend URL (no trailing slash).
4. Deploy and copy your Vercel URL (e.g. `https://ashvi-ai.vercel.app`).
5. Back in Render, set `FRONTEND_URL` to your Vercel URL (this configures CORS and email links) and redeploy if needed.

### Portfolio / Demo Notes
- **1-click Demo Login:** `render.yaml` enables `ENABLE_DEMO_LOGIN=true`, showing a **Try Demo Account (No Signup)** button so recruiters can explore immediately without email verification.
- **SMTP on Free Tiers:** Render Free blocks outbound SMTP ports (`25`, `465`, `587`). Set `RESEND_API_KEY` or `BREVO_API_KEY` (plus `EMAIL_FROM`) so verification/reset emails work over HTTPS.
- **Neo4j Aura Free pausing:** Aura Free pauses after 3 days of no writes. The backend now starts normally even if Neo4j is paused so Login, Chat, and the Usage Dashboard remain online; only the Project Impact tab returns a friendly `503` message until resumed.
- **Hosted security:** `ENABLE_FILE_TOOLS=false` and `ENABLE_PROJECT_SCAN=false` are set by default on Render so visitors cannot read or modify server files.
- **OpenAI budget:** Set a monthly spending limit in your OpenAI dashboard before sharing your live link publicly.
