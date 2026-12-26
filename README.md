# employeed.ai — Autonomous Career Intelligence Agent

employeed.ai is a modular multi-step career intelligence agent built with Next.js 16, TypeScript, Tailwind CSS v4, FastAPI, LangGraph, OpenAI API, PostgreSQL with SQLAlchemy 2.0, PDF/DOCX parsing, and ReportLab PDF generation.

## Local Setup (Without Docker)

### 1. Backend Setup

1. Navigate to `backend/`:
   ```bash
   cd backend
   ```
2. Create and activate a Python virtual environment:
   ```bash
   python -m venv .venv
   source .venv/Scripts/activate  # On Windows Git Bash / PowerShell: .venv\Scripts\Activate.ps1
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Create `.env` from `.env.example` and set your `OPENAI_API_KEY` and `DATABASE_URL` (pointing to your local PostgreSQL instance).
5. Run the FastAPI development server:
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```
   Confirm readiness at `http://localhost:8000/health/ready`.

### 2. Frontend Setup

1. Navigate to `frontend/`:
   ```bash
   cd frontend
   ```
2. Install dependencies:
   ```bash
   npm install
   ```
3. Run the Next.js development server:
   ```bash
   npm run dev
   ```
   Open `http://localhost:3000` in your browser.
