"""Compressed photo upload endpoints for customer service requests (max 3 images)."""

from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.models.user import User
from app.schemas.request import UploadedImageOut, UploadImagesOut

router = APIRouter(prefix="/uploads", tags=["uploads"])

_ALLOWED_CONTENT_TYPES: dict[str, str] = {
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}


def _has_valid_image_magic(data: bytes, ext: str) -> bool:
    if ext == ".jpg":
        return data.startswith(b"\xff\xd8\xff")
    if ext == ".png":
        return data.startswith(b"\x89PNG\r\n\x1a\n")
    if ext == ".webp":
        return len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    return False


@router.post(
    "/request-images",
    response_model=UploadImagesOut,
    status_code=status.HTTP_201_CREATED,
)
async def upload_request_images(
    files: list[UploadFile] = File(...),
    current_user: User = Depends(get_current_user),
) -> UploadImagesOut:
    """Upload up to 3 compressed images (JPEG/PNG/WEBP, max 2 MB each) for a request."""
    settings = get_settings()

    if not files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please attach at least 1 image.",
        )

    if len(files) > settings.MAX_REQUEST_IMAGES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Maximum {settings.MAX_REQUEST_IMAGES} images allowed per request.",
        )

    user_dir = Path(settings.UPLOAD_DIR) / "requests" / str(current_user.id)
    user_dir.mkdir(parents=True, exist_ok=True)

    uploaded: list[UploadedImageOut] = []
    for file in files:
        content_type = (file.content_type or "").lower()
        ext = _ALLOWED_CONTENT_TYPES.get(content_type)
        if ext is None:
            raise HTTPException(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail="Only JPEG, PNG, or WEBP images are supported.",
            )

        raw_bytes = await file.read()
        if not raw_bytes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded image file is empty.",
            )

        if len(raw_bytes) > settings.MAX_IMAGE_SIZE_BYTES:
            max_mb = settings.MAX_IMAGE_SIZE_BYTES / (1024 * 1024)
            raise HTTPException(
                status_code=413,
                detail=f"Image exceeds {max_mb:.1f} MB compressed limit.",
            )

        if not _has_valid_image_magic(raw_bytes, ext):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or corrupted image file content.",
            )

        stored_name = f"{uuid.uuid4().hex}{ext}"
        target_path = user_dir / stored_name
        target_path.write_bytes(raw_bytes)

        uploaded.append(
            UploadedImageOut(
                url=f"/uploads/requests/{current_user.id}/{stored_name}",
                filename=stored_name,
                size_bytes=len(raw_bytes),
                content_type=content_type,
            )
        )

    return UploadImagesOut(images=uploaded)
