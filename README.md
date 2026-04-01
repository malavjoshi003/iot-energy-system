# EnergyIQ — IoT Energy Optimization SaaS Platform

A production-grade full-stack IoT energy monitoring platform with role-based dashboards, real-time sensor simulation, Chart.js analytics, and CSV export.

## Quick Start

### 1. Backend (Flask API)

```bash
cd backend
pip install -r requirements.txt
python app.py
```

Backend runs on: **http://127.0.0.1:5000**

### 2. Frontend (React + Vite)

```bash
cd frontend
npm install
npm run dev
```

Frontend runs on: **http://localhost:5173**

### 3. Open in Browser

Navigate to **http://localhost:5173** and log in:

| Role     | Username   | Password      |
|----------|------------|---------------|
| Operator | `operator` | `operator123` |
| Manager  | `manager`  | `manager123`  |

## Architecture

```
energy-monitoring-system/
├── backend/
│   ├── app.py              # Flask entry point
│   ├── config.py           # Configuration & thresholds
│   ├── models.py           # SQLite models
│   ├── auth.py             # JWT authentication
│   ├── routes.py           # API endpoints
│   ├── simulator.py        # IoT sensor simulator
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/     # Navbar, charts, protected routes
│   │   ├── context/        # Auth context
│   │   ├── pages/          # Login, User & Manager dashboards
│   │   ├── api.js          # API wrapper
│   │   ├── App.jsx         # Router setup
│   │   ├── index.css       # Design system
│   │   └── main.jsx        # Entry point
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
└── README.md
```

## Features

- **JWT Authentication** with secure password hashing
- **Role-Based Access Control** (Operator / Manager)
- **Real-Time Sensor Simulation** (2-second interval)
- **Live Dashboard** with KPIs, metrics, device toggle, health indicators, alerts
- **Advanced Analytics** (Manager only) — energy timeline, weekly comparison, peak power, health score
- **CSV Export** of energy logs
- **Responsive Design** — works on desktop, tablet, and mobile
