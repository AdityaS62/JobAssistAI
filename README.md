# ⚡ JobAssistAI — Personal AI-Powered Job Acquisition Assistant

A fully functional, modular, production-ready personal automation system that finds relevant jobs daily, matches them intelligently with your resume, generates tailored application materials, and tracks your entire job search — all with human approval before anything goes out.

## 🎯 Features

| Module | Description |
|--------|-------------|
| **Job Aggregation** | Scrapes Greenhouse & Lever public APIs daily, normalizes and deduplicates |
| **Resume Intelligence** | Upload PDF/DOCX → AI extracts skills, experience, projects, keywords |
| **AI Job Matching** | Semantic embeddings + GPT analysis → 0-100 relevance score per job |
| **Resume Tailoring** | Rewrites bullet points to align with JD (never fabricates experience) |
| **Cover Letters** | 250-400 word tailored cover letters, no generic fluff |
| **Cold Emails** | Recruiter, hiring manager, and follow-up email templates |
| **Application Tracker** | Status tracking, follow-up reminders, response rate analytics |
| **Human Approval** | Full preview → manual approve → then YOU submit on the company site |

## 🚀 Quick Start

### 1. Prerequisites
- Python 3.11+
- An OpenAI API key

### 2. Setup

```bash
# Clone / navigate to the project
cd "automated project"

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.template .env
# Edit .env and add your OPENAI_API_KEY
```

### 3. Configure Job Sources

Edit `job_sources.yaml` to customize which companies and keywords to target:

```yaml
greenhouse:
  companies:
    - your-company-here
  keywords:
    - software engineer
    - your-role-here
```

### 4. Run

```bash
uvicorn app.main:app --reload --port 8000
```

Open **http://localhost:8000** in your browser.

## 📋 Workflow

1. **Upload Resume** → `/resume` page → drag & drop PDF/DOCX
2. **Fetch Jobs** → Dashboard → "Fetch Jobs" button (or wait for daily auto-scrape)
3. **AI Match** → Dashboard → "AI Match" to score all jobs
4. **Browse & Save** → `/jobs` → view matched jobs, save interesting ones
5. **Generate Materials** → Job detail page → Tailor resume, Generate cover letter
6. **Review & Approve** → `/review/{id}` → Preview everything → Approve
7. **Apply Manually** → Click "Apply on Site" to go to the company's application page

## 🏗 Architecture

```
app/
├── main.py              # FastAPI entry point + scheduler
├── config.py            # pydantic-settings configuration
├── database.py          # Async SQLAlchemy engine
├── models/              # SQLAlchemy ORM models
├── schemas/             # Pydantic request/response schemas
├── routers/             # API + HTML page routes
├── services/            # Core business logic
│   ├── scraper/         # Greenhouse & Lever scrapers
│   ├── resume_parser.py # PDF/DOCX → structured data
│   ├── ai_matcher.py    # Embedding-based job scoring
│   ├── resume_tailor.py # AI resume rewriting
│   ├── cover_letter.py  # Cover letter generation
│   ├── cold_email.py    # Email template generation
│   └── document_gen.py  # DOCX/PDF output
├── templates/           # Jinja2 HTML templates
└── static/              # CSS & JS
```

## 🔐 Security

- API keys in `.env` (never committed)
- Only uses public APIs (Greenhouse, Lever)
- No CAPTCHA bypass, no LinkedIn automation
- Human approval required before marking "applied"
- Rate limiting built into scrapers

## 📌 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Dashboard |
| `GET` | `/jobs` | Job listings |
| `GET` | `/resume` | Resume management |
| `GET` | `/applications` | Application tracker |
| `POST` | `/api/jobs/fetch` | Trigger job scraping |
| `POST` | `/api/resume/upload` | Upload & parse resume |
| `POST` | `/api/ai/match` | Score all jobs |
| `POST` | `/api/ai/tailor/{id}` | Generate tailored resume |
| `POST` | `/api/ai/cover-letter/{id}` | Generate cover letter |
| `POST` | `/api/ai/cold-email/{id}` | Generate cold email |
| `POST` | `/api/applications/{id}/approve` | Approve application |

## ⚠️ Compliance

This tool is for **private, personal use only**. It:
- Does NOT violate any platform ToS
- Does NOT bypass CAPTCHA
- Does NOT automate LinkedIn
- Does NOT send mass spam
- Requires human approval for all submissions
