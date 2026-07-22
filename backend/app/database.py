from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

import numpy as np


class RecallDatabase:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_schema()

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_schema(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS objects (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS episodes (
                    id TEXT PRIMARY KEY,
                    object_id TEXT NOT NULL REFERENCES objects(id),
                    object_name TEXT NOT NULL,
                    full_image_path TEXT NOT NULL,
                    crop_image_path TEXT NOT NULL,
                    embedding TEXT NOT NULL,
                    embedding_provider TEXT NOT NULL,
                    bbox TEXT NOT NULL,
                    room TEXT,
                    location TEXT,
                    nearby_objects TEXT,
                    scene_notes TEXT,
                    depth_path TEXT,
                    mask_path TEXT,
                    tracking_id TEXT,
                    scene_graph TEXT,
                    confidence REAL NOT NULL DEFAULT 1.0,
                    created_at TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_episodes_object_id ON episodes(object_id);
                CREATE INDEX IF NOT EXISTS idx_episodes_created_at ON episodes(created_at DESC);
                CREATE INDEX IF NOT EXISTS idx_objects_name ON objects(name);
                """
            )

    def insert_object(self, object_id: str, name: str, now: str) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO objects (id, name, created_at, updated_at)
                VALUES (?, ?, ?, ?)
                """,
                (object_id, name, now, now),
            )

    def find_object_by_name(self, name: str) -> sqlite3.Row | None:
        normalized = name.strip().casefold()
        with self.connect() as conn:
            return conn.execute(
                "SELECT * FROM objects WHERE lower(name) = lower(?) ORDER BY updated_at DESC LIMIT 1",
                (normalized,),
            ).fetchone()

    def touch_object(self, object_id: str, now: str) -> None:
        with self.connect() as conn:
            conn.execute("UPDATE objects SET updated_at = ? WHERE id = ?", (now, object_id))

    def insert_episode(self, payload: dict[str, Any]) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO episodes (
                    id, object_id, object_name, full_image_path, crop_image_path,
                    embedding, embedding_provider, bbox, room, location, nearby_objects,
                    scene_notes, depth_path, mask_path, tracking_id, scene_graph,
                    confidence, created_at
                ) VALUES (
                    :id, :object_id, :object_name, :full_image_path, :crop_image_path,
                    :embedding, :embedding_provider, :bbox, :room, :location, :nearby_objects,
                    :scene_notes, :depth_path, :mask_path, :tracking_id, :scene_graph,
                    :confidence, :created_at
                )
                """,
                payload,
            )

    def list_objects(self) -> list[sqlite3.Row]:
        with self.connect() as conn:
            return conn.execute(
                """
                SELECT
                    o.id,
                    o.name,
                    o.created_at,
                    o.updated_at,
                    COUNT(e.id) AS episode_count,
                    latest.created_at AS last_seen,
                    latest.crop_image_path AS last_crop_image_path,
                    latest.room AS room,
                    latest.location AS location,
                    latest.scene_notes AS scene_notes
                FROM objects o
                LEFT JOIN episodes e ON e.object_id = o.id
                LEFT JOIN episodes latest ON latest.id = (
                    SELECT id FROM episodes
                    WHERE object_id = o.id
                    ORDER BY created_at DESC
                    LIMIT 1
                )
                GROUP BY o.id
                ORDER BY COALESCE(last_seen, o.updated_at) DESC
                """
            ).fetchall()

    def list_episodes(self) -> list[sqlite3.Row]:
        with self.connect() as conn:
            return conn.execute("SELECT * FROM episodes ORDER BY created_at DESC").fetchall()

    def timeline(self, object_id: str) -> list[sqlite3.Row]:
        with self.connect() as conn:
            return conn.execute(
                "SELECT * FROM episodes WHERE object_id = ? ORDER BY created_at DESC",
                (object_id,),
            ).fetchall()


def encode_vector(vector: np.ndarray) -> str:
    return json.dumps(vector.astype(float).tolist(), separators=(",", ":"))


def decode_vector(value: str) -> np.ndarray:
    return np.asarray(json.loads(value), dtype=np.float32)


def encode_json(value: Any) -> str:
    return json.dumps(value, separators=(",", ":"))

