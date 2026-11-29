# AeroNagar Setup & Deployment Guide

## Prerequisites

- **Python** 3.11+ (tested on Python 3.15)
- **Node.js** 18+ and **npm**
- **Git** 2.40+
- **GitHub CLI (`gh`)** — optional, used for remote repository creation & collaboration setup

---

## 1. Backend Setup (FastAPI + SQLite)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Verify the backend health and interactive OpenAPI documentation:
- Health endpoint: `http://127.0.0.1:8000/health`
- Swagger UI: `http://127.0.0.1:8000/docs`

On first startup, the backend automatically initializes `aeronagar.db`, generates built-in Amaravati aerial sample images under `sample-data/sample_images/`, and seeds fleet, mission, construction, inspection, and safety records.

### Run Backend Tests

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

---

## 2. Frontend Setup (React + Vite)

```powershell
cd frontend
npm install
copy .env.example .env
npm run dev
```

Open the application in your browser at:
- `http://127.0.0.1:5173`

Vite automatically proxies `/api`, `/media`, and `/health` requests to the FastAPI backend on `127.0.0.1:8000`.

### Production Build

```powershell
cd frontend
npm run build
```

---

## 3. GitHub Repository & Collaborator Setup (If Not Yet Pushed)

If GitHub CLI authentication has not yet been completed on this machine:

```powershell
winget install --id GitHub.cli
gh auth login
gh repo create aeronagar-drone-operations-platform --public `
  --description "AI-powered drone operations, infrastructure monitoring, geospatial intelligence, construction progress tracking, and safety management platform for Amaravati." `
  --source=. --remote=origin --push
git push -u origin develop feature/backend feature/ai-gis feature/frontend
```

To invite the three team members as collaborators once usernames are available:

```powershell
gh api -X PUT repos/<owner>/aeronagar-drone-operations-platform/collaborators/<username1> -f permission=push
gh api -X PUT repos/<owner>/aeronagar-drone-operations-platform/collaborators/<username2> -f permission=push
gh api -X PUT repos/<owner>/aeronagar-drone-operations-platform/collaborators/<username3> -f permission=push
```
