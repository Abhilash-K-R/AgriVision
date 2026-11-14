"""Security utilities for request validation, sanitization, and upload hardening.

Provides magic-byte MIME validation, dimension bounds checking to prevent
decompression bombs, EXIF/GPS metadata stripping for privacy, and OWASP headers.
"""

from __future__ import annotations

import io

from fastapi import HTTPException, status
from PIL import Image
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

MAX_IMAGE_DIMENSION = 4096
MAX_TOTAL_PIXELS = 16_777_216  # 4096 x 4096 (16 MP)


def detect_and_validate_mime(image_bytes: bytes) -> str:
    """Validate image magic bytes to ensure file is genuinely a JPEG, PNG, or WebP.

    Args:
        image_bytes: Raw bytes from the uploaded file.

    Returns:
        Verified MIME string ("image/jpeg", "image/png", or "image/webp").

    Raises:
        HTTPException 415: If magic bytes do not match an allowed image signature.
    """
    if len(image_bytes) < 12:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Invalid image: file payload too small to verify signature",
        )

    # JPEG: starts with FF D8 FF
    if image_bytes.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"

    # PNG: starts with 89 50 4E 47 0D 0A 1A 0A
    if image_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"

    # WebP: RIFF header with WEBP signature at bytes 8..12
    if image_bytes.startswith(b"RIFF") and image_bytes[8:12] == b"WEBP":
        return "image/webp"

    raise HTTPException(
        status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
        detail=(
            "Unsupported file type. File header does not match JPEG, PNG, or WebP. "
            "Executable, script, or forged uploads are strictly blocked."
        ),
    )


def validate_and_strip_image(
    image_bytes: bytes,
    max_dim: int = MAX_IMAGE_DIMENSION,
    max_pixels: int = MAX_TOTAL_PIXELS,
) -> tuple[bytes, int, int]:
    """Validate image dimensions, guard against decompression bombs, and strip EXIF/GPS.

    Args:
        image_bytes: Raw bytes from the uploaded file.
        max_dim: Maximum allowed width or height in pixels.
        max_pixels: Maximum allowed total pixel count (width * height).

    Returns:
        tuple of (sanitized_image_bytes, width, height).

    Raises:
        HTTPException 400: If image is malformed, exceeds pixel limits,
            or fails decoding.
    """
    try:
        Image.MAX_IMAGE_PIXELS = max_pixels

        with Image.open(io.BytesIO(image_bytes)) as img:
            width, height = img.size

            if width > max_dim or height > max_dim:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        f"Image resolution ({width}x{height}) exceeds maximum "
                        f"allowed boundary of {max_dim}x{max_dim} pixels"
                    ),
                )

            if width * height > max_pixels:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        f"Image pixel count ({width * height}) exceeds safety "
                        f"limit of {max_pixels} pixels"
                    ),
                )

            # Re-encode to completely strip EXIF, GPS coordinates, and camera metadata
            clean_buf = io.BytesIO()
            fmt = img.format if img.format in ("JPEG", "PNG", "WEBP") else "JPEG"

            # Normalize mode to RGB for consistent inference
            converted = img.convert("RGB")
            converted.save(clean_buf, format=fmt, quality=95)
            sanitized_bytes = clean_buf.getvalue()

            return sanitized_bytes, width, height

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Malformed or corrupt image: {e}",
        ) from e


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Enforces essential OWASP security response headers across all HTTP responses."""

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        """Inject security headers into every outgoing response."""
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = (
            "geolocation=(), microphone=(), camera=(self)"
        )
        return response
