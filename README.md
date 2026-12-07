# ResumeAI

ResumeAI is a full-stack web app that rewrites an existing resume for a specific job description. It parses a PDF or DOCX resume, sends the text and the job description to Google Gemini, and returns a structured resume you can review, copy, or download as PDF or DOCX.

The model is instructed not to invent employers, titles, projects, skills, dates, or metrics. The backend also checks the response and removes claims that are not supported by the original resume. The match score is calculated on the server from keywords that actually appear in both documents. It is an estimate, not an official ATS score.

## Features

- Job description input with a character counter and length checks
- Drag-and-drop upload for PDF and DOCX, up to 10 MB
- Server-side file checks using file contents, not just the filename
- Section options: summary, skills, experience bullets, and ATS keywords
- Structured Gemini response validated with Pydantic
- Estimated match score, keyword comparison, and improvement suggestions
- Downloadable PDF and DOCX plus copy-to-clipboard
- Generate another version from the same resume and job description
- No permanent storage of uploaded resumes

## Technology

| Layer | Stack |
| --- | --- |
| Frontend | Next.js 16, React 19, TypeScript, Tailwind CSS, shadcn/ui, Lucide, Axios |
| Backend | Python, FastAPI, Pydantic |
| Parsing | PyMuPDF for PDF, python-docx for DOCX |
| Documents | ReportLab for PDF, python-docx for DOCX |
| AI | Google Gen AI SDK (`google-genai`) |

## Architecture

```text
Browser (Next.js)
  -> POST /api/v1/resume/parse        extract resume text
  -> POST /api/v1/resume/customize    Gemini + validation
  -> POST /api/v1/resume/download/pdf
  -> POST /api/v1/resume/download/docx
FastAPI
  -> parser, guardrails, scoring, document generators
Gemini API
```

The Gemini API key stays in the backend environment. The browser only talks to this API.

## Folder structure

```text
resume-customizer/
  frontend/          Next.js app
  backend/           FastAPI app
    app/api/         HTTP routes
    app/services/    parsing, Gemini, PDF, DOCX
    app/schemas/     Pydantic models
    tests/           API, parser, and guardrail tests
  README.md
  .gitignore
```

## Prerequisites

- Node.js 20 or newer (this project was built with Node 26)
- Python 3.12 or 3.13
- A Google AI Studio API key: https://aistudio.google.com/apikey

## Environment variables

Backend file: `backend/.env` (copy from `backend/.env.example`)

```env
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-3.8-flash
FRONTEND_URL=http://localhost:3000
MAX_FILE_SIZE_MB=10
```

`GEMINI_MODEL` must be a model your key is allowed to call. If a name is retired, change this value and restart the backend. Do not put the API key in the frontend.

Frontend file: `frontend/.env.local` (copy from `frontend/.env.example`)

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## How to run

Open two terminals.

### 1. Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

Edit `backend/.env` and set `GEMINI_API_KEY`.

```powershell
uvicorn app.main:app --reload --port 8000
```

Health check: http://localhost:8000/api/v1/health

Interactive API docs: http://localhost:8000/docs

### 2. Frontend

```powershell
cd frontend
copy .env.example .env.local
npm install
npm run dev
```

Open http://localhost:3000

### 3. Use the app

1. Paste a full job description (at least 80 characters).
2. Upload a text-based PDF or DOCX resume.
3. Choose which sections to customize.
4. Click **Optimize My Resume**.
5. Download PDF or DOCX, copy the text, or generate another version.

### Tests

```powershell
cd backend
pip install -r requirements-dev.txt
pytest
```

### Production build

```powershell
cd frontend
npm run build
npm start
```

## API

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/v1/health` | Service status and whether Gemini is configured |
| POST | `/api/v1/resume/parse` | Multipart file field `file`. Returns text and metadata |
| POST | `/api/v1/resume/customize` | JSON body: `job_description`, `resume_text`, `options`, `regenerate` |
| POST | `/api/v1/resume/download/pdf` | JSON body: `{ "resume": { ... } }` |
| POST | `/api/v1/resume/download/docx` | JSON body: `{ "resume": { ... } }` |

Errors return `{ "detail": "...", "code": "..." }` and do not include stack traces or the API key.

## Gemini

The backend uses the official `google-genai` SDK. The default model in `.env.example` is `gemini-3.8-flash`. The request asks for JSON that matches the Pydantic resume schema. If the payload is invalid, the server asks once for a correction. Contact details, skills, employers, and metrics are then checked against the original resume text. The displayed match score is recomputed from verified keyword overlap.

## Deployment

**Frontend (Vercel)**

1. Import this repository and set the root directory to `frontend`.
2. Set `NEXT_PUBLIC_API_URL` to the public backend URL.
3. Deploy.

**Backend (Render, Railway, or any container host)**

1. Use `backend/Dockerfile`.
2. Set `GEMINI_API_KEY`, `GEMINI_MODEL`, and `FRONTEND_URL` to the deployed site origin, for example `https://your-app.vercel.app`.
3. Expose port `8000`.

`FRONTEND_URL` is the browser origin allowed by CORS. The API key must stay on the server.

Local Docker for the API:

```powershell
cd backend
docker build -t resumeai-api .
docker run --env-file .env -p 8000:8000 resumeai-api
```

## Known limitations

- Scanned image-only PDFs have no text layer, so extraction fails. Export a text-based PDF instead.
- Password-protected PDFs are rejected.
- A rewritten sentence that introduces a new percentage or multi-digit number is dropped, even if the wording is otherwise fine.
- The match score is an estimate from keyword overlap. It is not a guarantee from an applicant-tracking system.
- The in-memory rate limit applies to one server process only.
- Resumes are not saved, and there are no user accounts.

## Screenshots

Run the app locally and capture:

1. The empty workspace with the job description and upload panel.
2. A completed customization with the match score, keywords, and resume preview.
3. The mobile layout at a narrow width.

Save those images under `docs/screenshots/` if you want them in the repository.
