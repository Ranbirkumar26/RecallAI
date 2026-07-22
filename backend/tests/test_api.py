from __future__ import annotations

import io

from fastapi.testclient import TestClient
from PIL import Image

from app.config import load_settings
from app.main import create_app


def image_file(color: tuple[int, int, int]) -> tuple[str, io.BytesIO, str]:
    image = Image.new("RGB", (80, 80), color)
    stream = io.BytesIO()
    image.save(stream, format="JPEG")
    stream.seek(0)
    return ("fixture.jpg", stream, "image/jpeg")


def client_for(tmp_path) -> TestClient:
    app = create_app(load_settings(tmp_path))
    return TestClient(app)


def test_remember_lists_object_and_timeline(tmp_path) -> None:
    client = client_for(tmp_path)

    response = client.post(
        "/api/remember",
        data={
            "object_name": "Wallet",
            "bbox_x": "0.1",
            "bbox_y": "0.1",
            "bbox_width": "0.8",
            "bbox_height": "0.8",
            "room": "Bedroom",
            "location": "Desk",
            "nearby_objects": "Laptop, notebook",
            "scene_notes": "On wooden table",
        },
        files={"image": image_file((130, 80, 30))},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["object"]["name"] == "Wallet"
    assert payload["episode"]["room"] == "Bedroom"

    objects = client.get("/api/objects").json()
    assert len(objects) == 1
    assert objects[0]["episode_count"] == 1

    timeline = client.get(f"/api/objects/{payload['object']['id']}/timeline").json()
    assert len(timeline) == 1
    assert timeline[0]["nearby_objects"] == "Laptop, notebook"


def test_find_by_name_and_image(tmp_path) -> None:
    client = client_for(tmp_path)
    client.post(
        "/api/remember",
        data={"object_name": "Passport", "room": "Drawer", "location": "Study"},
        files={"image": image_file((20, 70, 180))},
    )
    client.post(
        "/api/remember",
        data={"object_name": "Keys", "room": "Kitchen", "location": "Counter"},
        files={"image": image_file((220, 220, 40))},
    )

    text_response = client.post("/api/find", data={"query": "Where is my passport?"})
    assert text_response.status_code == 200
    assert text_response.json()["results"][0]["episode"]["object_name"] == "Passport"

    image_response = client.post("/api/find", data={"query": ""}, files={"image": image_file((20, 70, 180))})
    assert image_response.status_code == 200
    assert image_response.json()["results"][0]["episode"]["object_name"] == "Passport"

