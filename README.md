# CloudSense AI

CloudSense AI is a cloud cost management and optimization project. It processes cloud billing data, presents spending insights, detects unusual costs, forecasts upcoming expenditure, and suggests cost-optimization opportunities.

The repository contains two application interfaces that share the CloudSense AI project:

- **React + FastAPI edition** — the original web application, deployed on Render.
- **Streamlit edition** — an alternative dashboard experience with nine workspace pages, available on the `streamlit-version` branch.

## Live application

| Component | URL |
|---|---|
| React frontend | https://cloudsense-ai-frontend.onrender.com |
| FastAPI backend | https://cloudsense-ai-backend.onrender.com |
| API documentation | https://cloudsense-ai-backend.onrender.com/docs |

The Streamlit edition can be run locally using the instructions below. A public Streamlit deployment URL is not listed here.

## Features

- Import cloud billing data from CSV files.
- View total spending and provider-, service-, and region-level breakdowns.
- Explore spending patterns and trends through charts.
- Detect unusual spending using an Isolation Forest model through the backend.
- Generate a seven-day cost forecast.
- Review cost-optimization recommendations and estimated savings.
- Ask billing-related questions through the Streamlit assistant.
- Generate downloadable PDF cost reports.
- Check backend connectivity and manage application session settings.

## Technology stack

| Layer | Technologies |
|---|---|
| React frontend | React, Vite, Tailwind CSS, React Router, Recharts |
| Streamlit interface | Python, Streamlit, Pandas, Requests, ReportLab |
| Backend API | Python, FastAPI, Uvicorn, Pandas |
| Machine learning | Scikit-learn, Isolation Forest |
| Reporting | ReportLab (Streamlit PDF reports), jsPDF and jsPDF AutoTable (React reports) |
| Deployment | Render (React frontend and FastAPI backend) |

## Repository structure

```text
CloudSense-AI/
├── backend/
│   ├── app/
│   │   ├── ml/
│   │   ├── routers/
│   │   └── main.py
│   └── requirements.txt
├── frontend/
│   ├── src/
│   ├── package.json
│   └── vite.config.js
├── streamlit_app/
│   ├── components/
│   ├── pages/
│   ├── utils/
│   ├── assets/
│   ├── requirements.txt
│   └── streamlit_app.py
├── .streamlit/
│   └── config.toml
├── .gitignore
└── README.md
```

## Run locally

### 1. FastAPI backend

Python 3.12 is recommended for the Streamlit edition. Create a virtual environment locally rather than committing it to Git.

**Windows PowerShell:**

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Backend: http://127.0.0.1:8000  
API documentation: http://127.0.0.1:8000/docs

### 2. React frontend

Open a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Vite normally serves the frontend at http://localhost:5173.

### 3. Streamlit edition

Open another terminal:

```powershell
cd streamlit_app
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run streamlit_app.py
```

Streamlit normally opens at http://localhost:8501.

The Streamlit app uses the deployed FastAPI backend by default. To use a different backend, set `API_BASE_URL` before starting Streamlit:

```powershell
$env:API_BASE_URL = "http://127.0.0.1:8000"
streamlit run streamlit_app.py
```

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/billing/upload` | Upload and process a billing CSV |
| POST | `/api/anomaly/detect` | Detect unusual spending |
| POST | `/api/forecast/predict` | Generate a cost forecast |
| POST | `/api/recommendations/generate` | Generate optimization recommendations |
| GET | `/health` | Check backend health |

## Git branches

- `main` — original React + FastAPI application and Render deployment.
- `streamlit-version` — Streamlit edition and its interface improvements.

Keep local virtual environments, dependency folders such as `node_modules`, secrets, and generated cache files out of commits. Install dependencies from the relevant requirements or package manifest instead.

## Future improvements

- Direct integrations with AWS, Microsoft Azure, and Google Cloud billing.
- Automated and real-time cost monitoring and alerts.
- More advanced forecasting and optimization models.
- Cloud resource-level recommendations.
- User authentication and persistent billing history.

## Author

**Sai Sumanth**  
B.Tech – Artificial Intelligence and Machine Learning  
Pallavi Engineering College, JNTUH
