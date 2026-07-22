# RecallAI Agent Guide

This file is for future LLM agents working on RecallAI. Read it before changing code.

## Project Intent

RecallAI is a local-first visual episodic memory MVP. The product goal is to remember object observations and later retrieve them by text, image similarity, and scene context. It is currently a portfolio demo, not a production service.

## Current Stack

- Frontend: React 18, TypeScript, Vite, lucide-react.
- Backend: FastAPI, SQLite, Pillow, NumPy.
- Tests: pytest for backend, Vitest and Testing Library for frontend.
- Local data: `backend/data/`, ignored by Git.

## Important Files

- `README.md`: main product and developer guide.
- `SECURITY.md`: vulnerability notes and risk register.
- `docs/ci-workflow.yml`: GitHub Actions template. It is not active because the initial push token lacked `workflow` scope.
- `backend/app/main.py`: FastAPI app, API endpoints, request/response models.
- `backend/app/database.py`: SQLite schema and helpers.
- `backend/app/embeddings.py`: provider abstraction, fallback descriptor, optional OpenCLIP provider.
- `backend/app/image_ops.py`: image decode, EXIF handling, bbox crop logic.
- `frontend/src/App.tsx`: complete UI workflow.
- `frontend/src/api.ts`: API client.
- `frontend/src/types.ts`: frontend view of API types.

## Local Commands

Backend setup:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
```

Backend dev server:

```bash
source .venv/bin/activate
PYTHONPATH=backend uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Frontend setup and server:

```bash
cd frontend
npm install
npm run dev
```

Verification:

```bash
source .venv/bin/activate
PYTHONPATH=backend pytest backend/tests -q
cd frontend
npm run test
npm run build
npm audit --audit-level=moderate
```

## Development Rules

- Keep the app local-first unless the user explicitly asks for cloud deployment.
- Do not commit local user memories from `backend/data/`.
- Keep API response shapes aligned with `frontend/src/types.ts`.
- Add tests when changing matching, persistence, bbox handling, or endpoint behavior.
- Prefer small provider interfaces for future ML upgrades.
- Do not install heavyweight ML dependencies by default unless requested.
- Use Python 3.11 for backend work.

## Known Weak Areas

- No auth.
- No upload size cap.
- No encrypted local storage.
- No deletion or data export flow.
- Fallback embeddings are simple and can confuse visually similar objects.
- Text search is keyword-based, not semantic.
- Similarity search is linear over SQLite rows.
- Model fields for depth, masks, tracking, and scene graph are placeholders.

## Good Next Tasks

1. Add server-side upload size and MIME validation.
2. Add object/episode deletion endpoints and UI controls.
3. Add a Python dependency audit command to CI or docs.
4. Add object detection provider interface and a lightweight detector option.
5. Add OpenCLIP install path and tests behind an optional extra.
6. Add a seeded demo dataset script that uses synthetic or public sample images only.
7. Add a GitHub Actions workflow for backend tests, frontend tests, build, and npm audit.
