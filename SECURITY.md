# Security And Vulnerability Notes

RecallAI is currently a local portfolio MVP. Do not expose it directly to the public internet without addressing the risks below.

## Current Security Posture

- Intended deployment: local machine only.
- Authentication: none.
- Authorization: none.
- Transport security: local HTTP only.
- Storage: unencrypted SQLite plus unencrypted image files.
- Data sensitivity: high, because uploaded/captured images can reveal people, homes, documents, locations, and personal possessions.

## Vulnerability Snapshot

Last local checks performed during implementation:

- `npm audit --audit-level=moderate`: `0 vulnerabilities`
- `PYTHONPATH=backend pytest backend/tests -q`: `4 passed`
- `pip-audit -r backend/requirements.txt`: `No known vulnerabilities found`
- `npm run test`: `1 passed`
- `npm run build`: passed

Dependabot is configured for both package ecosystems. A GitHub Actions workflow template is available at `docs/ci-workflow.yml`; copy it to `.github/workflows/ci.yml` after authenticating with a GitHub token that has the `workflow` scope.

Recommended manual Python audit:

```bash
source .venv/bin/activate
pip install pip-audit
pip-audit -r backend/requirements.txt
```

## Risk Register

| Area | Risk | Current Mitigation | Recommended Fix |
| --- | --- | --- | --- |
| Auth | Anyone who can reach the backend can read and create memories. | Localhost development only. | Add auth before any network deployment. |
| Local media | Images and crops are sensitive and stored unencrypted. | `backend/data/` is ignored by Git. | Add deletion, export, encryption-at-rest option, and privacy warnings. |
| Upload size | Large files can consume memory or disk. | None beyond normal server limits. | Add request size limit and image dimension cap. |
| Image parsing | Malformed images are parsed by Pillow. | Bad images return `400`; Pillow handles decoding. | Set `Image.MAX_IMAGE_PIXELS`, validate MIME, reject huge dimensions. |
| Path traversal | Media endpoint could be abused if path handling is wrong. | Backend resolves path and checks it stays under media root. | Keep tests around `/api/media/{path}` when changing file serving. |
| Rate limiting | Repeated requests can fill disk and slow the app. | None. | Add local quota or rate limit for production-like use. |
| CORS | Frontend/backend are designed for local dev. | CORS only allows common local Vite origins; Vite proxy is preferred. | Tighten origins per deployment. |
| Search accuracy | Fallback visual embeddings are not robust ML recognition. | Results show confidence and reason. | Use CLIP/DINO embeddings and evaluate retrieval quality. |
| Data deletion | No UI/API to delete stored memories. | Manual deletion of `backend/data/`. | Add object/episode delete endpoints and UI. |
| Dependency drift | Package vulnerabilities can appear later. | Dependabot is configured; CI workflow template is in `docs/`. | Enable the CI workflow with a token that has `workflow` scope; add CodeQL if the project grows. |

## Privacy Notes

- Do not commit `backend/data/`.
- Do not upload private images to public issue trackers.
- Treat screenshots and demo videos as potentially sensitive.
- If using real personal objects, prefer local-only demos.

## Before Public Deployment

Minimum checklist:

1. Add authentication and authorization.
2. Add TLS at the edge.
3. Add upload size, file type, and image dimension validation.
4. Add deletion/export controls.
5. Add dependency scanning for npm and Python.
6. Add logging policy that avoids recording private image paths or user-entered notes.
7. Add a data retention policy.
8. Add secure deployment settings for CORS, host binding, and secrets.
