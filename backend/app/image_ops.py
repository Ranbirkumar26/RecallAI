from __future__ import annotations

import io
from dataclasses import dataclass

from PIL import Image, ImageOps


@dataclass(frozen=True)
class BBox:
    x: float
    y: float
    width: float
    height: float

    def normalized(self) -> "BBox":
        return BBox(
            x=max(0.0, min(1.0, self.x)),
            y=max(0.0, min(1.0, self.y)),
            width=max(0.01, min(1.0, self.width)),
            height=max(0.01, min(1.0, self.height)),
        )

    def as_dict(self) -> dict[str, float]:
        box = self.normalized()
        return {"x": box.x, "y": box.y, "width": box.width, "height": box.height}


def load_image_from_bytes(data: bytes) -> Image.Image:
    image = Image.open(io.BytesIO(data))
    image = ImageOps.exif_transpose(image)
    return image.convert("RGB")


def crop_image(image: Image.Image, bbox: BBox | None) -> Image.Image:
    if bbox is None:
        return image.copy()

    box = bbox.normalized()
    image_width, image_height = image.size
    left = int(box.x * image_width)
    top = int(box.y * image_height)
    right = int(min(image_width, left + box.width * image_width))
    bottom = int(min(image_height, top + box.height * image_height))

    if right <= left or bottom <= top:
        return image.copy()

    return image.crop((left, top, right, bottom))


def save_jpeg(image: Image.Image, path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, format="JPEG", quality=90, optimize=True)

