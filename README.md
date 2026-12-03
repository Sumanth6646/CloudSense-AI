CloudSense AI

An intelligent cloud cost management system that analyzes billing data, detects unusual spending, forecasts future costs, and provides optimization recommendations.

Live Demo

Frontend:
https://cloudsense-ai-frontend.onrender.com

Backend API:
https://cloudsense-ai-backend.onrender.com

API Documentation:
https://cloudsense-ai-backend.onrender.com/docs

Features
Cloud billing CSV upload
Cloud cost dashboard
Provider-wise and service-wise analysis
Spending trend visualization
AI-based anomaly detection
Seven-day cost forecasting
Cloud cost optimization recommendations
Potential savings estimation
PDF report generation
AI Assistant for billing-related questions
Global currency support
Responsive web interface
Tech Stack
Frontend
React.js
Vite
Tailwind CSS
React Router
Recharts
Backend
Python
FastAPI
Uvicorn
Pandas
Machine Learning
Scikit-learn
Isolation Forest
Reporting
jsPDF
jsPDF AutoTable
Deployment
Render
How It Works
Cloud Billing CSV
       ↓
Billing Data Processing
       ↓
FastAPI Backend
       ↓
 ┌───────────────┬───────────────┬────────────────┐
 │               │               │
Anomaly       Forecast      Recommendations
Detection
 │               │               │
 └───────────────┴───────────────┘
                 ↓
          CloudSense AI Dashboard
                 ↓
       Reports / AI Assistant
Project Structure
CloudSense-AI/
├── backend/
│   ├── app/
│   │   ├── ml/
│   │   ├── routers/
│   │   └── main.py
│   ├── requirements.txt
│   └── .python-version
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── context/
│   │   ├── pages/
│   │   ├── routes/
│   │   └── utils/
│   └── package.json
│
├── .gitignore
└── README.md
Running Locally
Backend
cd backend
.\venv312\Scripts\Activate.ps1
pip install -r requirements.txt
python -m uvicorn app.main:app --reload

Backend:

http://127.0.0.1:8000

API Docs:

http://127.0.0.1:8000/docs
Frontend

Open another terminal:

cd frontend
npm install
npm run dev

Frontend:

http://localhost:5173
API Endpoints
Method	Endpoint	Purpose
POST	/api/billing/upload	Upload billing CSV
POST	/api/anomaly/detect	Detect anomalies
POST	/api/forecast/predict	Generate forecast
POST	/api/recommendations/generate	Generate recommendations
GET	/health	Backend health check
Future Scope
Direct AWS, Azure, and Google Cloud billing integration
Real-time cost monitoring
Automated cost alerts
Advanced forecasting models
Cloud resource-level optimization
User authentication and persistent billing history
Author

Sai Sumanth
B.Tech – Artificial Intelligence and Machine Learning
Pallavi Engineering College, JNTUH
