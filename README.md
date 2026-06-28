# AI Resume Analyzer

> Scan your resume the way an ATS does. Get a calibrated ATS score, a skill-gap breakdown, and AI-generated improvement suggestions — in under a minute.

A full-stack, production-structured web app that analyzes a resume against a job description using a hybrid pipeline: a deterministic local ATS scoring engine blended with Google Gemini for qualitative AI feedback (summary, strengths/weaknesses, suggestions, grammar, and a rewritten summary).

---

## ✨ Features

- **ATS Score** — a calibrated 0-100 score blending keyword match, skill match, experience, education, action-verb usage, and formatting.
- **Skill Gap Analysis** — matched vs. missing skills, cross-referenced between resume and job description.
- **AI Resume Summary & Rewrite** — Gemini-generated overview and a tailored rewrite of the resume's summary section.
- **Grammar & Action-Verb Suggestions** — flags weak/passive phrasing and clarity issues.
- **History & Profile** — every scan is saved; track your average score and trend over time.
- **Downloadable PDF Report** — a polished report with charts, generated on demand.
- **JWT Authentication** — secure registration/login with hashed passwords.

---

## 🏗️ Architecture

```mermaid
graph TD
    A["React + Vite Frontend<br/>(TailwindCSS, Recharts, Framer Motion)"] -->|REST API + JWT Bearer| B["FastAPI Backend"]
    B --> C[("SQLite Database<br/>Users · Resumes · Analysis History")]
    B --> D["Local ATS Engine<br/>(deterministic scoring)"]
    B --> E["Google Gemini API<br/>(qualitative analysis)"]
    B --> F["PyMuPDF / python-docx<br/>(resume text extraction)"]
    B --> G["ReportLab + Matplotlib<br/>(PDF report generation)"]
```

**Request flow for an analysis:**

1. Frontend uploads the resume file → backend extracts text (`resume_parser.py`) and stores it.
2. Frontend submits the job description → backend runs `ats_engine.py` (always succeeds, no AI dependency) and `gemini_service.py` (qualitative judgement) in `services/analysis_service.py`, which blends both into one result.
3. Result is persisted to `AnalysisHistory` and returned to the frontend.
4. On request, `services/report_generator.py` renders the same result as a downloadable PDF.

---

## 🧰 Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React (Vite), TailwindCSS, React Router, Axios, Recharts, Framer Motion |
| Backend | Python, FastAPI |
| Database | SQLite via SQLAlchemy ORM |
| AI | Google Gemini API |
| Resume Parsing | PyMuPDF (PDF), python-docx (DOCX) |
| Auth | JWT (python-jose) + bcrypt (passlib) |
| PDF Reports | ReportLab + Matplotlib |
| Deployment | Docker, Docker Compose, Nginx |

---

## 📁 Project Structure

```
ai-resume-analyzer/
├── backend/
│   ├── routers/              # auth_router, resume_router, history_router
│   ├── services/             # analysis_service, report_generator
│   ├── main.py                # FastAPI app entrypoint
│   ├── config.py              # environment-driven settings
│   ├── database.py            # SQLAlchemy engine/session
│   ├── models.py               # ORM models (User, Resume, AnalysisHistory)
│   ├── schemas.py              # Pydantic request/response models
│   ├── auth.py                  # JWT + password hashing
│   ├── utils.py                  # file validation, JSON extraction helpers
│   ├── resume_parser.py           # PDF/DOCX text extraction
│   ├── ats_engine.py                # local deterministic ATS scoring
│   ├── gemini_service.py             # Gemini API integration
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── api/client.js           # Axios instance + JWT interceptor
│   │   ├── context/AuthContext.jsx   # auth state/actions
│   │   ├── components/                # Logo, Card, ScoreGauge, layouts, ProtectedRoute
│   │   └── pages/                       # Home, Login, Register, Dashboard, UploadResume,
│   │                                        Results, History, Profile, NotFound
│   ├── package.json
│   ├── tailwind.config.js
│   ├── vite.config.js
│   ├── nginx.conf
│   └── Dockerfile
├── docker-compose.yml
├── .gitignore
└── README.md
```

---

## 🚀 Getting Started (Local Development)

### Prerequisites

- Python 3.11+
- Node.js 20+
- A [Google Gemini API key](https://aistudio.google.com/app/apikey)

### 1. Clone the repository

```bash
git clone <your-fork-url> ai-resume-analyzer
cd ai-resume-analyzer
```

### 2. Backend setup

```bash
cd backend
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env
# then edit .env and set GEMINI_API_KEY and SECRET_KEY

uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The API is now live at `http://localhost:8000`, with interactive docs at `http://localhost:8000/docs`.

### 3. Frontend setup

In a new terminal:

```bash
cd frontend
npm install
npm run dev
```

The app is now live at `http://localhost:5173`. The Vite dev server proxies `/api/*` to the backend automatically (see `vite.config.js`).

---

## 🐳 Docker Deployment

The entire stack (backend + frontend, served via Nginx) can be run with a single command:

```bash
# from the project root
cp backend/.env.example backend/.env
# edit backend/.env and set GEMINI_API_KEY and SECRET_KEY

docker compose up --build
```

- Frontend: `http://localhost`
- Backend API: `http://localhost:8000`

SQLite data, uploaded resumes, and generated PDF reports persist across restarts via named Docker volumes (`backend_data`, `backend_uploads`, `backend_reports`).

To stop and remove containers (keeping volumes/data):

```bash
docker compose down
```

To also wipe persisted data:

```bash
docker compose down -v
```

---

## 🔐 Environment Variables

Defined in `backend/.env` (see `backend/.env.example` for the full template):

| Variable | Description | Default |
|---|---|---|
| `ENVIRONMENT` | `development` or `production` | `development` |
| `DEBUG` | Enables verbose SQL logging | `True` |
| `SECRET_KEY` | JWT signing secret — **must** be changed in production | — |
| `JWT_ALGORITHM` | JWT signing algorithm | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | JWT validity window | `1440` |
| `DATABASE_URL` | SQLAlchemy database URL | `sqlite:///./resume_analyzer.db` |
| `GEMINI_API_KEY` | Google Gemini API key | — |
| `GEMINI_MODEL` | Gemini model name | `gemini-1.5-flash` |
| `MAX_UPLOAD_SIZE_MB` | Max resume upload size | `5` |
| `CORS_ORIGINS` | Allowed frontend origins (JSON array) | `["http://localhost:5173"]` |

---

## 📡 API Documentation

Full interactive docs (Swagger UI) are auto-generated by FastAPI at `/docs` once the backend is running.

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `POST` | `/register` | — | Create a new user account, returns a JWT |
| `POST` | `/login` | — | Authenticate, returns a JWT |
| `POST` | `/upload-resume` | ✅ | Upload a PDF/DOCX resume, extracts and stores its text |
| `POST` | `/analyze` | ✅ | Run the hybrid ATS + AI analysis for a resume against a job description |
| `GET` | `/history` | ✅ | List all past analyses for the current user |
| `DELETE` | `/history/{id}` | ✅ | Delete a specific analysis record |
| `GET` | `/profile` | ✅ | Current user's profile + aggregate stats |
| `GET` | `/history/{id}/report` | ✅ | Download the analysis as a PDF report |

All authenticated endpoints expect a header: `Authorization: Bearer <access_token>`.

**Example: analyze a resume**

```bash
curl -X POST http://localhost:8000/analyze \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "resume_id": 1,
    "job_title": "Senior Frontend Engineer",
    "job_description": "We are looking for a React developer with 5+ years..."
  }'
```

**Response shape (`AnalysisResult`):**

```json
{
  "ats_score": 88,
  "keyword_match": 83,
  "experience_score": 91,
  "education_score": 85,
  "matched_skills": ["React", "TypeScript", "AWS"],
  "missing_skills": ["GraphQL"],
  "summary": "...",
  "strengths": ["..."],
  "weaknesses": ["..."],
  "suggestions": ["..."],
  "grammar": ["..."],
  "action_verb_suggestions": ["..."],
  "resume_rewrite": "..."
}
```

---

## 🖼️ Screenshots

> Add screenshots here after running the app locally — drop image files into `docs/screenshots/` and reference them below.

| Dashboard | Results |
|---|---|
| `docs/screenshots/dashboard.png` | `docs/screenshots/results.png` |

| Upload | History |
|---|---|
| `docs/screenshots/upload.png` | `docs/screenshots/history.png` |

---

## 🔮 Future Enhancements

- Alembic migrations for schema evolution (currently `Base.metadata.create_all`)
- PostgreSQL support for production deployments
- Multi-resume comparison against a single job description
- Export the AI rewrite directly into a formatted `.docx`
- Email verification + password reset flow
- Per-user rate limiting on `/analyze` (Gemini API cost control)
- Resume version history with diff view between scans
- LinkedIn profile import as an alternative resume source
- Automated test suite (pytest for backend, Vitest/RTL for frontend)

---

## 📄 License

This project is provided as-is for educational and portfolio purposes. Add your preferred license (MIT, Apache 2.0, etc.) here.
