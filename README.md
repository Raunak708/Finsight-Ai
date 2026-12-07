# FinSight AI

**FinSight AI** is a full-stack personal finance and expense analysis assistant powered by FastAPI, PostgreSQL, Pandas, React, Recharts, and OpenAI (`gpt-4o-mini`).

## Tech Stack
- **Frontend:** React 18 (Vite), Tailwind CSS, Recharts, Axios, Lucide React
- **Backend:** Python 3.10+, FastAPI, Pandas, SQLAlchemy + Psycopg2, Pydantic, OpenAI Python SDK
- **Database:** PostgreSQL 16 (with `docker-compose.yml`)

## Project Structure
```text
├── docker-compose.yml
├── .env.example
├── sample_data/
│   └── sample_transactions.csv
├── backend/
│   ├── main.py
│   ├── config.py
│   ├── database.py
│   ├── models.py
│   ├── schemas.py
│   ├── requirements.txt
│   ├── routers/
│   │   ├── transactions.py
│   │   ├── analytics.py
│   │   ├── chat.py
│   │   └── reports.py
│   ├── services/
│   │   ├── csv_service.py
│   │   ├── categorisation_service.py
│   │   ├── analytics_service.py
│   │   ├── anomaly_service.py
│   │   └── ai_service.py
│   └── tests/
│       └── test_api.py
└── frontend/
    ├── index.html
    ├── package.json
    ├── vite.config.js
    ├── tailwind.config.js
    └── src/
        ├── App.jsx
        ├── services/api.js
        ├── utils/format.js
        └── components/
```

## Quickstart Guide

### 1. Configure Environment Variables
Copy `.env.example` to `.env` at the repository root and set your `OPENAI_API_KEY`:

```powershell
Copy-Item .env.example .env
```

### 2. Start PostgreSQL
```powershell
docker compose up -d postgres
```

### 3. Start the FastAPI Backend
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Interactive API docs will be available at `http://localhost:8000/docs`.

### 4. Start the React Frontend
In a second terminal:
```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser and click **Load Sample Data** (or upload `sample_data/sample_transactions.csv`) to test the full analytics, anomaly review, and AI chat workflow.

### 5. Run Backend Tests
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```
