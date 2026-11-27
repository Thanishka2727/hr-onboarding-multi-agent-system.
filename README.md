# HR Onboarding Multi-Agent System (Prototype)

Prototype implementing:
- **Module 1:** Employee Profile Creation
- **Module 2:** AI-Based Onboarding Task Generation (template-driven, modular for future LLM replacement)

## Project Structure

```text
hr-onboarding-system/
├── backend/
│   ├── database.py         # SQLite tables (employees, onboarding_tasks) & connection helper
│   ├── main.py             # FastAPI app and employee/task API endpoints
│   ├── models.py           # Pydantic validation & response models
│   ├── task_templates.py   # Centralized role templates & department assignments
│   ├── task_generator.py   # Modular task generator service
│   └── requirements.txt    # Python dependencies
└── frontend/
    ├── src/
    │   ├── api/
    │   │   ├── client.js
    │   │   ├── employees.js
    │   │   └── tasks.js
    │   ├── components/
    │   │   ├── EmployeeForm.jsx
    │   │   ├── EmployeeTable.jsx
    │   │   └── OnboardingTasksSection.jsx
    │   ├── App.jsx
    │   └── App.css
    └── package.json
```

## How to Run

### 1. Start the Backend (FastAPI + SQLite)

```powershell
cd backend
.\venv\Scripts\Activate.ps1
uvicorn main:app --reload --port 8000
```

- Backend API: `http://127.0.0.1:8000`
- Interactive API Docs (Swagger UI): `http://127.0.0.1:8000/docs`

### 2. Start the Frontend (React + Vite)

Open a second terminal:

```powershell
cd frontend
npm run dev
```

- Frontend Dashboard: `http://localhost:5173`
