# AeroNagar Project Workflow

## Local development

Work on a feature branch from `develop`, keep frontend and backend runnable
independently, and use simulated data only until a real integration is explicitly
approved. The integrated Day 1 foundation is verified on `develop` before it is
merged to `main`.

```powershell
# Terminal 1
cd backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

# Terminal 2
cd frontend
npm install
npm run dev
```

## Verification checklist

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
cd ..\frontend
npm run build
```

Confirm `GET http://127.0.0.1:8000/api/health` returns `status: healthy` and
`GET http://127.0.0.1:8000/api/dashboard` states `SIMULATED SAMPLE DATA`.

## Git workflow

Review `git diff` and `git status` before committing. Use a meaningful commit
message, push the verified branch to its matching `origin` branch, and do not
start the next feature day until the current verification checklist passes.
