# The Lost & Found Detective
### Lost Something? Let AI Find It!

An enterprise-grade, privacy-first, AI-powered campus Lost & Found recovery platform powered by a **Central AI Orchestrator** and **5 Specialized AI Agents**, built with **React + TypeScript + Vite + Tailwind CSS**, **Python FastAPI**, **Google Gemini Vision**, and **Supabase PostgreSQL / Auth / Storage** (with a seamless zero-config Local Full-Stack + Interactive Demo Mode).

---

## Architecture Overview

### 5 Specialized AI Agents + Central Orchestrator
1. **Image Detective Agent (`backend/app/agents/image_detective.py`)**
   - Visual Intelligence Specialist using Google Gemini Vision (or Pillow perceptual dHash + dominant color CV heuristic in local fallback mode).
   - Extracts object category, dominant colors, visible brand, and distinctive visual traits.
2. **Smart Matching Agent (`backend/app/agents/matching_agent.py`)**
   - Weighted multi-signal scoring: Visual Similarity (35%), Description Alignment (25%), Category & Color (15%), Location Proximity (15%), Time Compatibility (10%).
   - Produces Low / Medium / High confidence labels, matching reasons, and conflicting details without declaring ownership solely from visual similarity.
3. **Ownership Verification Agent (`backend/app/agents/verification_agent.py`)**
   - Generates 3 item-specific verification questions from protected details without exposing expected answers.
   - Evaluates answers, detects suspicious/incomplete claims, and requires explicit administrator approval before handover.
4. **Notification Agent (`backend/app/agents/notification_agent.py`)**
   - Dispatches deduplicated, privacy-preserving in-app notifications (plus optional SMTP/SMS hooks).
5. **Recovery Coordinator Agent (`backend/app/agents/recovery_agent.py`)**
   - Tracks the 8-state recovery lifecycle (`Match Found` → `Awaiting Verification` → `Verification In Progress` → `Verification Approved` → `Handover Scheduled` → `Successfully Recovered`, plus `Rejected` and `Disputed`).
6. **AI Orchestrator (`backend/app/agents/orchestrator.py`)**
   - Coordinates structured JSON handoffs between agents with `orchestrator_max_turns=10` and per-agent timeout guards.

---

## Project Structure

```text
lost-found-detective/
├── frontend/                  # React + TypeScript + Vite + Tailwind CSS
├── backend/                   # Python + FastAPI + Multi-Agent System + Pytest
├── database/
│   ├── migrations/
│   │   ├── 001_initial_schema.sql
│   │   ├── 002_rls_policies.sql
│   │   └── 003_storage_policies.sql
│   └── seed.sql
├── .env.example
└── render.yaml
```

---

## Quick Start (Local Full-Stack + Interactive Demo Mode)

### 1. Backend (FastAPI)
```bash
cd lost-found-detective/backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### 2. Frontend (React + Vite)
```bash
cd lost-found-detective/frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

### Demo Accounts (Seeded Automatically in Local Mode)
| Role | Email | Password |
| :--- | :--- | :--- |
| **Student (Lost Owner)** | `student@campus.edu` | `Detective123!` |
| **Finder** | `finder@campus.edu` | `Detective123!` |
| **Administrator** | `admin@campus.edu` | `AdminPass123!` |

Or use the one-click **Student / Finder / Admin** demo buttons on the Login page and top bar!

---

## Production Setup (Supabase + Google Gemini + Vercel + Render)

1. **Supabase**:
   - Create a Supabase project and run the SQL files in `database/migrations/` in order (`001` → `002` → `003`) in the SQL Editor.
   - Set `SUPABASE_URL`, `SUPABASE_ANON_KEY`, and `SUPABASE_SERVICE_ROLE_KEY` in the backend environment only (never expose `SUPABASE_SERVICE_ROLE_KEY` in frontend `VITE_` vars).
2. **Google Gemini API**:
   - Set `GEMINI_API_KEY` (and optional `GEMINI_MODEL=gemini-2.5-flash`) in backend `.env`.
3. **Backend Deployment (Render)**:
   - Connect `lost-found-detective/render.yaml` (`rootDir: backend`, build: `pip install -r requirements.txt`, start: `uvicorn main:app --host 0.0.0.0 --port $PORT`).
4. **Frontend Deployment (Vercel)**:
   - Set Root Directory to `lost-found-detective/frontend`, build command `npm run build`, output directory `dist`, and configure `VITE_API_BASE_URL` to your Render backend URL.

---

## Running Tests
```bash
cd lost-found-detective/backend
pytest -v
```
```bash
cd lost-found-detective/frontend
npm run build
```
