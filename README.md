# RecallAI

RecallAI is a local-first visual episodic memory demo. It lets a user teach the app what an object looks like, attach scene context such as room and nearby objects, and later search memory by text, image, or both.

The project is intentionally built as a portfolio-ready MVP with a clean path toward stronger computer vision models. The current version runs without heavyweight ML dependencies by using a deterministic image descriptor, while keeping the backend organized around pluggable embedding providers.

## Current Status

- Working local web demo.
- Browser UI for camera/upload capture, object naming, bounding box selection, search, object index, and timeline.
- FastAPI backend with SQLite metadata and local media storage.
- Deterministic fallback visual embeddings using color, texture, low-resolution appearance, and perceptual hash features.
- Optional OpenCLIP provider hook is present but not installed by default.
- No authentication, encryption, cloud sync, mobile AR, or production deployment yet.

## Quick Start

### Backend

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
PYTHONPATH=backend uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Health check:

```bash
curl http://127.0.0.1:8000/api/health
```

Expected shape:

```json
{"status":"ok","embedding_provider":"fallback-color-texture"}
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open the Vite URL printed by the terminal, usually `http://127.0.0.1:5173` or `http://127.0.0.1:5174` if the default port is occupied.

## Demo Flow

1. Start the backend and frontend.
2. In the Remember panel, upload an image or start the camera and capture a frame.
3. Drag across the object to create a bounding box. Leaving the full image selected is allowed.
4. Enter an object name such as `Wallet`, `Keys`, or `Passport`.
5. Add optional scene context: room, location, nearby objects, and notes.
6. Save the memory.
7. In the Find panel, search by natural language text, query image, or both.
8. Click a result to inspect its object timeline and last-seen context.

## Repository Layout

```text
.
├── AGENTS.md                  # Operating notes for future LLM agents
├── SECURITY.md                # Vulnerability notes, threat model, and risk register
├── README.md                  # Human-facing project handbook
├── backend/
│   ├── app/
│   │   ├── config.py          # Data paths and environment settings
│   │   ├── database.py        # SQLite schema and persistence helpers
│   │   ├── embeddings.py      # Embedding provider interface and fallback descriptor
│   │   ├── image_ops.py       # Image loading, bbox normalization, crop saving
│   │   └── main.py            # FastAPI app and public API endpoints
│   ├── requirements.txt       # Python dependencies
│   └── tests/                 # API and embedding tests
└── frontend/
    ├── package.json           # React/Vite scripts and dependencies
    ├── vite.config.ts         # Vite dev server and /api proxy
    └── src/
        ├── App.tsx            # Main product UI
        ├── api.ts             # Frontend API client
        ├── styles.css         # App styling
        └── types.ts           # Shared frontend API types
```

Local runtime state is intentionally ignored by Git:

```text
backend/data/                  # SQLite DB and uploaded/cropped media
frontend/node_modules/
frontend/dist/
.venv/
```

## Architecture

### Remember Pipeline

```text
image upload or webcam capture
  -> user confirms object name and bounding box
  -> FastAPI loads image with Pillow
  -> bbox is normalized to [0, 1]
  -> object crop is generated
  -> embedding provider encodes crop
  -> full image and crop are saved under backend/data/media/
  -> object and episode metadata are written to SQLite
```

### Find Pipeline

```text
text query and/or query image
  -> image query is embedded when present
  -> all stored episode embeddings are loaded
  -> cosine similarity ranks visual matches
  -> text query matches object name and scene fields
  -> mixed queries combine visual and text scores
  -> API returns top-ranked episodes with thumbnails and context
```

### Memory Model

RecallAI stores episodes, not just objects. An object can have many observations over time.

Object-level fields:

- `id`
- `name`
- `created_at`
- `updated_at`
- latest episode summary

Episode-level fields:

- `id`
- `object_id`
- `object_name`
- `full_image_path`
- `crop_image_path`
- `embedding`
- `embedding_provider`
- `bbox`
- `room`
- `location`
- `nearby_objects`
- `scene_notes`
- `depth_path`
- `mask_path`
- `tracking_id`
- `scene_graph`
- `confidence`
- `created_at`

The depth, mask, tracking, and scene graph fields are reserved for later upgrades.

## Backend API

Base URL during local development:

```text
http://127.0.0.1:8000
```

### `GET /api/health`

Returns service status and active embedding provider.

### `POST /api/remember`

Multipart form fields:

- `image`: required image file.
- `object_name`: required object name.
- `bbox_x`, `bbox_y`, `bbox_width`, `bbox_height`: normalized bounding box values from `0` to `1`.
- `room`: optional text.
- `location`: optional text.
- `nearby_objects`: optional text.
- `scene_notes`: optional text.

Returns:

- object metadata.
- newly-created episode metadata.
- media URLs for full image and crop.

### `POST /api/find`

Multipart form fields:

- `query`: optional natural-language search string.
- `image`: optional query image.

At least one of `query` or `image` is required.

Returns ranked results with:

- matching episode.
- confidence score.
- match reason.

### `GET /api/objects`

Returns all remembered objects with latest sighting summary.

### `GET /api/objects/{object_id}/timeline`

Returns all episodes for one object, newest first.

### `GET /api/media/{media_path}`

Serves local media from `backend/data/media/`. The backend resolves paths and rejects attempts to escape the media directory.

## Embedding Providers

### Default: fallback descriptor

The default provider is `fallback-color-texture`. It is deterministic and lightweight:

- color histograms
- low-resolution RGB appearance
- edge histogram
- average-hash style binary pattern
- L2 normalization

This is not semantically equivalent to CLIP or DINO. It is good enough for a local demo where visually similar objects/images should rank higher than unrelated ones.

### Optional: OpenCLIP

The code includes an `OpenClipEmbeddingProvider`, but `open_clip` and `torch` are not installed by default because they are large and machine-specific.

To experiment later:

```bash
source .venv/bin/activate
pip install open_clip_torch torch
RECALLAI_EMBEDDING_PROVIDER=openclip PYTHONPATH=backend uvicorn app.main:app --reload --port 8000
```

Use `RECALLAI_EMBEDDING_PROVIDER=auto` to try OpenCLIP and fall back to the lightweight descriptor if OpenCLIP cannot load.

## Testing

Backend:

```bash
source .venv/bin/activate
PYTHONPATH=backend pytest backend/tests -q
```

Frontend:

```bash
cd frontend
npm run test
npm run build
npm audit --audit-level=moderate
```

Last verified locally:

- Backend tests: `4 passed`
- Backend `pip-audit`: `No known vulnerabilities found`
- Frontend smoke test: `1 passed`
- Frontend production build: passed
- Frontend npm audit: `0 vulnerabilities`

Dependabot is configured for frontend npm packages and backend Python requirements. A GitHub Actions CI template is available at `docs/ci-workflow.yml`; copy it to `.github/workflows/ci.yml` after authenticating with a GitHub token that has the `workflow` scope.

Recommended manual Python audit:

```bash
source .venv/bin/activate
pip install pip-audit
pip-audit -r backend/requirements.txt
```

## Security And Vulnerability Notes

Read `SECURITY.md` before treating this as more than a local demo.

Important known risks:

- No authentication or authorization.
- No TLS in local development.
- Stored images may contain sensitive personal or location information.
- SQLite database and media files are not encrypted.
- No upload size limit yet.
- Basic image type handling only; images are parsed by Pillow.
- No rate limiting.
- No CSRF protection because this is not a production web deployment.
- No model-safety layer or privacy redaction.
- Fallback embeddings are not robust against adversarial or confusing images.

The current design is suitable for a local portfolio demo, not for internet exposure.

## Roadmap

High-value next steps:

1. Add upload size limits and stricter MIME validation.
2. Add a `pip-audit` or Dependabot workflow.
3. Add object deletion and local data reset controls.
4. Add true object detection with YOLO or GroundingDINO.
5. Add SAM2 segmentation for masks.
6. Add OpenCLIP/DINO as the default visual embedding provider.
7. Replace NumPy linear search with FAISS or Qdrant once memory volume grows.
8. Add scene graph extraction and relationship search.
9. Add optional depth estimation with Depth Anything V2.
10. Add mobile/AR guidance after the core memory model is stronger.

## Notes For Future Agents

Start with `AGENTS.md`, then read this README, then inspect:

- `backend/app/main.py`
- `backend/app/embeddings.py`
- `backend/app/database.py`
- `frontend/src/App.tsx`
- `SECURITY.md`
- `docs/ci-workflow.yml`

Do not commit `backend/data/`; it contains local user images and the SQLite database.
