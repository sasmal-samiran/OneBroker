"""Supabase Storage REST service (server-side only, zero extra SDK dependencies).

Public property photos go to SUPABASE_PUBLIC_BUCKET.
Sensitive verification documents go to SUPABASE_PRIVATE_BUCKET (accessed via signed URLs).
"""

from uuid import uuid4

import httpx
from fastapi import HTTPException, status

from app.core.config import get_settings

ALLOWED_IMAGE_TYPES: dict[str, str] = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}
ALLOWED_DOC_TYPES: dict[str, str] = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "application/pdf": ".pdf",
}
MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_DOC_BYTES = 10 * 1024 * 1024  # 10 MB


def _require_storage_config() -> tuple[str, str, str, str]:
    settings = get_settings()
    if not settings.storage_configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Supabase Storage is not configured. Add SUPABASE_SERVICE_ROLE_KEY to backend/.env.",
        )
    return (
        settings.supabase_url,
        settings.supabase_service_role_key,
        settings.supabase_public_bucket,
        settings.supabase_private_bucket,
    )


def _auth_headers(service_role_key: str, content_type: str | None = None) -> dict[str, str]:
    headers = {
        "apikey": service_role_key,
        "Authorization": f"Bearer {service_role_key}",
    }
    if content_type:
        headers["Content-Type"] = content_type
    return headers


def _matches_magic_bytes(content: bytes, content_type: str) -> bool:
    if content_type == "image/jpeg":
        return content.startswith(b"\xff\xd8\xff")
    if content_type == "image/png":
        return content.startswith(b"\x89PNG\r\n\x1a\n")
    if content_type == "image/webp":
        return len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP"
    if content_type == "application/pdf":
        return content.startswith(b"%PDF-")
    return False


def _validate_file(
    content: bytes,
    content_type: str | None,
    allowed: dict[str, str],
    max_bytes: int,
    label: str,
) -> tuple[str, str]:
    mime = (content_type or "").split(";")[0].strip().lower()
    if mime not in allowed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported {label} type. Allowed: {', '.join(sorted(allowed.keys()))}.",
        )
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Uploaded {label} is empty.",
        )
    if len(content) > max_bytes:
        mb = max_bytes // (1024 * 1024)
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"{label.capitalize()} exceeds maximum size of {mb} MB.",
        )
    if not _matches_magic_bytes(content, mime):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Uploaded {label} contents do not match declared type '{mime}'.",
        )
    return mime, allowed[mime]


def ensure_buckets_exist() -> dict[str, str]:
    """Ensure the public property-images and private owner-documents buckets exist."""
    base_url, key, public_bucket, private_bucket = _require_storage_config()
    results: dict[str, str] = {}
    with httpx.Client(timeout=15) as client:
        for bucket_name, is_public in ((public_bucket, True), (private_bucket, False)):
            check = client.get(
                f"{base_url}/storage/v1/bucket/{bucket_name}",
                headers=_auth_headers(key),
            )
            if check.status_code == 200:
                results[bucket_name] = "exists"
                continue
            create = client.post(
                f"{base_url}/storage/v1/bucket",
                headers=_auth_headers(key, "application/json"),
                json={"id": bucket_name, "name": bucket_name, "public": is_public},
            )
            if create.status_code not in (200, 201):
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail=f"Failed to create Supabase Storage bucket '{bucket_name}'.",
                )
            results[bucket_name] = "created"
    return results


def upload_property_image(property_id: str, content: bytes, content_type: str | None) -> tuple[str, str]:
    """Validate and upload a property image to the public bucket; returns (object_key, public_url)."""
    base_url, key, public_bucket, _ = _require_storage_config()
    mime, ext = _validate_file(content, content_type, ALLOWED_IMAGE_TYPES, MAX_IMAGE_BYTES, "image")
    object_key = f"properties/{property_id}/{uuid4().hex}{ext}"

    response = httpx.post(
        f"{base_url}/storage/v1/object/{public_bucket}/{object_key}",
        headers={**_auth_headers(key, mime), "x-upsert": "false"},
        content=content,
        timeout=30,
    )
    if response.status_code not in (200, 201):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to upload image to Supabase Storage.",
        )

    public_url = f"{base_url}/storage/v1/object/public/{public_bucket}/{object_key}"
    return object_key, public_url


def delete_object(bucket_name: str, object_key: str) -> None:
    """Delete an object from Supabase Storage; ignores missing objects."""
    base_url, key, _, _ = _require_storage_config()
    response = httpx.delete(
        f"{base_url}/storage/v1/object/{bucket_name}/{object_key}",
        headers=_auth_headers(key),
        timeout=15,
    )
    if response.status_code not in (200, 204, 404):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to delete file from Supabase Storage.",
        )


def upload_owner_document(owner_id: str, content: bytes, content_type: str | None) -> str:
    """Validate and upload a private owner verification document; returns object_key."""
    base_url, key, _, private_bucket = _require_storage_config()
    mime, ext = _validate_file(content, content_type, ALLOWED_DOC_TYPES, MAX_DOC_BYTES, "document")
    object_key = f"owners/{owner_id}/{uuid4().hex}{ext}"

    response = httpx.post(
        f"{base_url}/storage/v1/object/{private_bucket}/{object_key}",
        headers={**_auth_headers(key, mime), "x-upsert": "false"},
        content=content,
        timeout=30,
    )
    if response.status_code not in (200, 201):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to upload verification document to Supabase Storage.",
        )
    return object_key


def create_signed_document_url(object_key: str, expires_in: int = 300) -> str:
    """Generate a short-lived signed URL for a private owner document."""
    base_url, key, _, private_bucket = _require_storage_config()
    response = httpx.post(
        f"{base_url}/storage/v1/object/sign/{private_bucket}/{object_key}",
        headers=_auth_headers(key, "application/json"),
        json={"expiresIn": expires_in},
        timeout=15,
    )
    if response.status_code != 200:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to generate signed URL for verification document.",
        )
    signed_path = response.json().get("signedURL", "")
    if not signed_path:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Supabase Storage did not return a signed URL.",
        )
    if signed_path.startswith("http"):
        return signed_path
    return f"{base_url}/storage/v1{signed_path}"
