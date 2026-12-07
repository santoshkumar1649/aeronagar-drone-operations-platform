# AeroNagar setup guide

## Prerequisites

- Python 3.10+ (the verified environment is Python 3.15)
- Node.js/npm
- A PowerShell or equivalent shell

## Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Verify with:

- `http://127.0.0.1:8000/api/health`
- `http://127.0.0.1:8000/docs`

Startup creates/initialises the local SQLite records, media directories and built-in sample images. Backend environment variables are read from the process environment; the backend does not automatically load a `.env` file.

Run tests:

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m compileall -q app tests
```

## Frontend

In a second shell:

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev -- --host 127.0.0.1
```

Open `http://127.0.0.1:5173`. Vite proxies `/api`, `/media` and `/health` to the backend.

Production build:

```powershell
cd frontend
npm run build
```

## Configuration references

- Root [.env.example](../.env.example) lists backend and frontend reference variables.
- Frontend [`.env.example`](../frontend/.env.example) sets `VITE_API_BASE_URL`.
- The running API is documented by FastAPI at `/docs`; the maintained endpoint summary is [api-reference.md](api-reference.md).

This guide intentionally does not include repository creation, push or collaborator commands. Those are environment-specific and are outside the local application setup.

## Vercel and Render deployment

For Vercel, set the project **Root Directory** to `frontend`, use `npm run build` as the build command, and `dist` as the output directory. The rewrite in [frontend/vercel.json](../frontend/vercel.json) lets React Router URLs resolve to the SPA instead of returning 404.

Set this Vercel environment variable for Production (and Preview if needed):

```text
VITE_API_BASE_URL=https://aeronagar-drone-operations-platform.onrender.com/api/v1
```

Set this Render backend environment variable to allow browser requests from the deployed frontend:

```text
CORS_ORIGINS=https://aeronagar-drone-operations-platform-1ut5ynix2.vercel.app
```

The frontend and backend do not use authentication credentials; these are public URL/CORS settings, not secrets. Redeploy after changing environment variables. Render's local SQLite database is ephemeral unless a persistent disk is configured.

## YOLO26 CPU inspection environment

The verified YOLO environment is separate from the existing backend environment and uses Python 3.13 on Windows:

```powershell
cd backend
& "C:\Program Files\Python313\python.exe" -m venv .venv-yolo
.\.venv-yolo\Scripts\python.exe -m pip install -r requirements.txt
.\.venv-yolo\Scripts\python.exe -m pip install -r requirements-yolo.txt
```

Download and verify the official pretrained weight with the standalone smoke test:

```powershell
cd ..
backend\.venv-yolo\Scripts\python.exe backend\scripts\yolo26_standalone.py `
  --image sample-data\sample_images\seed_access_road_crack.png
```

The weight is stored at `backend/models/yolo26n.pt`, which is ignored by Git. Set `AERONAGAR_YOLO_MODEL` to use a different general or future custom model. The API reports `YOLO26 READY`, `MODEL WEIGHTS MISSING`, `MODEL INITIALIZATION FAILED`, or an explicit heuristic fallback status; heuristic results are never labelled as YOLO detections.
