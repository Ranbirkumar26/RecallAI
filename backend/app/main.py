from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from .config import Settings, load_settings
from .database import RecallDatabase, decode_vector, encode_json, encode_vector
from .embeddings import cosine_similarity, get_embedding_provider
from .image_ops import BBox, crop_image, load_image_from_bytes, save_jpeg


class BBoxOut(BaseModel):
    x: float
    y: float
    width: float
    height: float


class EpisodeOut(BaseModel):
    id: str
    object_id: str
    object_name: str
    crop_url: str
    full_image_url: str
    bbox: BBoxOut
    timestamp: str
    room: str | None = None
    location: str | None = None
    nearby_objects: str | None = None
    scene_notes: str | None = None
    confidence: float
    embedding_provider: str


class ObjectOut(BaseModel):
    id: str
    name: str
    created_at: str
    updated_at: str
    episode_count: int
    last_seen: str | None = None
    last_thumbnail_url: str | None = None
    room: str | None = None
    location: str | None = None
    scene_notes: str | None = None


class RememberResponse(BaseModel):
    object: ObjectOut
    episode: EpisodeOut


class FindResult(BaseModel):
    episode: EpisodeOut
    score: float
    match_reason: str


class FindResponse(BaseModel):
    query: str | None
    embedding_provider: str
    results: list[FindResult]


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def clean_optional(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    return value or None


def media_url(path: str) -> str:
    return f"/api/media/{path}"


def row_to_episode(row) -> EpisodeOut:
    bbox = BBoxOut.model_validate_json(row["bbox"])
    return EpisodeOut(
        id=row["id"],
        object_id=row["object_id"],
        object_name=row["object_name"],
        crop_url=media_url(row["crop_image_path"]),
        full_image_url=media_url(row["full_image_path"]),
        bbox=bbox,
        timestamp=row["created_at"],
        room=row["room"],
        location=row["location"],
        nearby_objects=row["nearby_objects"],
        scene_notes=row["scene_notes"],
        confidence=float(row["confidence"]),
        embedding_provider=row["embedding_provider"],
    )


def row_to_object(row) -> ObjectOut:
    thumbnail = media_url(row["last_crop_image_path"]) if row["last_crop_image_path"] else None
    return ObjectOut(
        id=row["id"],
        name=row["name"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
        episode_count=int(row["episode_count"]),
        last_seen=row["last_seen"],
        last_thumbnail_url=thumbnail,
        room=row["room"],
        location=row["location"],
        scene_notes=row["scene_notes"],
    )


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    settings.media_dir.mkdir(parents=True, exist_ok=True)

    db = RecallDatabase(settings.db_path)
    provider = get_embedding_provider(settings.embedding_provider)

    app = FastAPI(title="RecallAI", version="0.1.0")
    app.state.settings = settings
    app.state.db = db
    app.state.embedding_provider = provider

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "embedding_provider": provider.name}

    @app.post("/api/remember", response_model=RememberResponse)
    async def remember(
        image: Annotated[UploadFile, File()],
        object_name: Annotated[str, Form()],
        bbox_x: Annotated[float, Form()] = 0.0,
        bbox_y: Annotated[float, Form()] = 0.0,
        bbox_width: Annotated[float, Form()] = 1.0,
        bbox_height: Annotated[float, Form()] = 1.0,
        room: Annotated[str | None, Form()] = None,
        location: Annotated[str | None, Form()] = None,
        nearby_objects: Annotated[str | None, Form()] = None,
        scene_notes: Annotated[str | None, Form()] = None,
    ) -> RememberResponse:
        name = object_name.strip()
        if not name:
            raise HTTPException(status_code=400, detail="Object name is required.")

        image_bytes = await image.read()
        if not image_bytes:
            raise HTTPException(status_code=400, detail="Image is required.")

        try:
            full_image = load_image_from_bytes(image_bytes)
        except Exception as exc:
            raise HTTPException(status_code=400, detail="Could not read image.") from exc

        bbox = BBox(bbox_x, bbox_y, bbox_width, bbox_height).normalized()
        crop = crop_image(full_image, bbox)
        vector = provider.embed_image(crop)

        timestamp = now_iso()
        existing = db.find_object_by_name(name)
        object_id = existing["id"] if existing else str(uuid.uuid4())
        if existing is None:
            db.insert_object(object_id, name, timestamp)
        else:
            db.touch_object(object_id, timestamp)

        episode_id = str(uuid.uuid4())
        media_prefix = Path("objects") / object_id
        full_rel = str(media_prefix / f"{episode_id}_full.jpg")
        crop_rel = str(media_prefix / f"{episode_id}_crop.jpg")
        save_jpeg(full_image, settings.media_dir / full_rel)
        save_jpeg(crop, settings.media_dir / crop_rel)

        db.insert_episode(
            {
                "id": episode_id,
                "object_id": object_id,
                "object_name": name,
                "full_image_path": full_rel,
                "crop_image_path": crop_rel,
                "embedding": encode_vector(vector),
                "embedding_provider": provider.name,
                "bbox": encode_json(bbox.as_dict()),
                "room": clean_optional(room),
                "location": clean_optional(location),
                "nearby_objects": clean_optional(nearby_objects),
                "scene_notes": clean_optional(scene_notes),
                "depth_path": None,
                "mask_path": None,
                "tracking_id": None,
                "scene_graph": None,
                "confidence": 1.0,
                "created_at": timestamp,
            }
        )

        objects = [row_to_object(row) for row in db.list_objects()]
        object_out = next(obj for obj in objects if obj.id == object_id)
        episode_row = db.timeline(object_id)[0]
        return RememberResponse(object=object_out, episode=row_to_episode(episode_row))

    @app.post("/api/find", response_model=FindResponse)
    async def find(
        query: Annotated[str | None, Form()] = None,
        image: Annotated[UploadFile | None, File()] = None,
    ) -> FindResponse:
        cleaned_query = clean_optional(query)
        query_vector = None
        if image is not None:
            image_bytes = await image.read()
            if image_bytes:
                query_image = load_image_from_bytes(image_bytes)
                query_vector = provider.embed_image(query_image)

        if cleaned_query is None and query_vector is None:
            raise HTTPException(status_code=400, detail="Provide a text query, an image, or both.")

        scored: list[FindResult] = []
        query_text = cleaned_query.casefold() if cleaned_query else ""

        for row in db.list_episodes():
            visual_score = 0.0
            text_score = 0.0
            reasons: list[str] = []

            if query_vector is not None:
                visual_score = max(0.0, cosine_similarity(query_vector, decode_vector(row["embedding"])))
                reasons.append("visual similarity")

            if query_text:
                haystack = " ".join(
                    filter(
                        None,
                        [
                            row["object_name"],
                            row["room"],
                            row["location"],
                            row["nearby_objects"],
                            row["scene_notes"],
                        ],
                    )
                ).casefold()
                if query_text in row["object_name"].casefold():
                    text_score = 1.0
                    reasons.append("object name")
                elif query_text in haystack:
                    text_score = 0.75
                    reasons.append("scene text")
                else:
                    tokens = [token for token in query_text.replace("?", " ").split() if len(token) > 2]
                    overlap = sum(1 for token in tokens if token in haystack)
                    text_score = min(0.6, overlap / max(1, len(tokens))) if tokens else 0.0
                    if overlap:
                        reasons.append("keyword overlap")

            if query_vector is not None and query_text:
                score = 0.65 * visual_score + 0.35 * text_score
            elif query_vector is not None:
                score = visual_score
            else:
                score = text_score

            if score <= 0.02:
                continue

            scored.append(
                FindResult(
                    episode=row_to_episode(row),
                    score=round(float(score), 4),
                    match_reason=", ".join(reasons) or "memory match",
                )
            )

        scored.sort(key=lambda item: (item.score, item.episode.timestamp), reverse=True)
        return FindResponse(
            query=cleaned_query,
            embedding_provider=provider.name,
            results=scored[:12],
        )

    @app.get("/api/objects", response_model=list[ObjectOut])
    def objects() -> list[ObjectOut]:
        return [row_to_object(row) for row in db.list_objects()]

    @app.get("/api/objects/{object_id}/timeline", response_model=list[EpisodeOut])
    def timeline(object_id: str) -> list[EpisodeOut]:
        rows = db.timeline(object_id)
        if not rows:
            raise HTTPException(status_code=404, detail="Object not found.")
        return [row_to_episode(row) for row in rows]

    @app.get("/api/media/{media_path:path}")
    def media(media_path: str) -> FileResponse:
        candidate = (settings.media_dir / media_path).resolve()
        media_root = settings.media_dir.resolve()
        if media_root not in candidate.parents and candidate != media_root:
            raise HTTPException(status_code=404, detail="Media not found.")
        if not candidate.exists() or not candidate.is_file():
            raise HTTPException(status_code=404, detail="Media not found.")
        return FileResponse(candidate)

    return app


app = create_app()

