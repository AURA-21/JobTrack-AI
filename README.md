# JobTrack AI – Job Application Tracker

A responsive job search dashboard with a React frontend, FastAPI backend, and persistent SQLite storage. It supports application management, search and status filters, interview dates, summary statistics, and a Recharts status chart.

## Requirements

- Python 3.10+
- Node.js 18+

## Start the backend

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload
```

The API is available at `http://localhost:8000`; interactive API docs are at `http://localhost:8000/docs`. SQLite is created at `backend/jobtrack.db` on first run. Set `JOBTRACK_DB` to change its location.

## Start the frontend

In another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. The frontend calls `http://localhost:8000/api` by default. Set `VITE_API_URL` before starting Vite to use a different API base URL.

## Run tests and build

```powershell
cd backend
pip install -r requirements.txt
pytest -q
```

```powershell
cd frontend
npm install
npm test
npm run build
```

The backend tests cover create, read, update, delete, statistics, filtering, validation, and missing-record behavior.
