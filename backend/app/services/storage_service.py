"""Supabase Storage integration helper with local fallback."""

from __future__ import annotations

import logging
import uuid
from pathlib import Path
from typing import Optional

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


async def upload_to_supabase_storage(
    bucket: str,
    file_bytes: bytes,
    filename: str,
    content_type: str = "application/octet-stream",
    folder: str = "",
) -> dict:
    """
    Upload bytes to Supabase Storage (`SUPABASE_URL/storage/v1/object/{bucket}/{path}`)
    using SUPABASE_SERVICE_KEY. Falls back to local UPLOAD_DIR if storage
    is unreachable (e.g., offline unit tests).

    Returns {"storage_path": str, "url": str, "backend": "supabase" | "local"}.
    """
    suffix = Path(filename or "file").suffix.lower()
    obj_name = f"{uuid.uuid4()}{suffix}"
    rel_path = f"{folder.strip('/')}/{obj_name}" if folder else obj_name

    # Save local copy for fast serving/OCR or offline test fallback
    local_dir = Path(settings.UPLOAD_DIR) / bucket
    local_dir.mkdir(parents=True, exist_ok=True)
    local_file = local_dir / obj_name
    local_file.write_bytes(file_bytes)

    service_key = getattr(settings, "SUPABASE_SERVICE_KEY", "") or ""
    supabase_url = (settings.SUPABASE_URL or "").rstrip("/")

    if supabase_url and service_key:
        upload_url = f"{supabase_url}/storage/v1/object/{bucket}/{rel_path}"
        headers = {
            "Authorization": f"Bearer {service_key}",
            "apikey": service_key,
            "Content-Type": content_type or "application/octet-stream",
            "x-upsert": "true",
        }
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(upload_url, content=file_bytes, headers=headers)
                if resp.status_code in (200, 201):
                    signed_url = await create_signed_url(bucket, rel_path)
                    return {
                        "storage_path": f"{bucket}/{rel_path}",
                        "url": signed_url or f"{supabase_url}/storage/v1/object/public/{bucket}/{rel_path}",
                        "backend": "supabase",
                    }
                logger.warning("Supabase Storage upload failed (%s): %s", resp.status_code, resp.text)
        except Exception as exc:
            logger.warning("Supabase Storage unreachable (%s); using local fallback", exc)

    return {
        "storage_path": str(local_file),
        "url": f"/api/files/{bucket}/{obj_name}",
        "backend": "local",
    }


async def create_signed_url(
    bucket: str,
    rel_path: str,
    expires_in: int = 3600,
) -> Optional[str]:
    service_key = getattr(settings, "SUPABASE_SERVICE_KEY", "") or ""
    supabase_url = (settings.SUPABASE_URL or "").rstrip("/")
    if not supabase_url or not service_key:
        return None
    sign_url = f"{supabase_url}/storage/v1/object/sign/{bucket}/{rel_path}"
    headers = {
        "Authorization": f"Bearer {service_key}",
        "apikey": service_key,
    }
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.post(sign_url, json={"expiresIn": expires_in}, headers=headers)
            if resp.status_code == 200:
                signed_part = resp.json().get("signedURL", "")
                if signed_part.startswith("http"):
                    return signed_part
                return f"{supabase_url}/storage/v1{signed_part}"
    except Exception as exc:
        logger.debug("Signed URL generation failed: %s", exc)
    return None
