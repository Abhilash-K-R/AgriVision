# ADR 0012: Upload Security Hardening, EXIF GPS Stripping, and API Defense-in-Depth

## Status
Accepted

## Context
As AgriVision transitions to a production deployment on Render and Vercel, the `/predict` endpoint accepts binary file uploads from public internet clients. Naive file upload implementations introduce severe security vulnerabilities:
1. **MIME/Extension Spoofing:** Attackers can rename PHP/shell scripts or executable binaries with a `.jpg` extension to bypass extension-only checks.
2. **Decompression Bombs (Pixel Flood):** Maliciously crafted images with small file sizes but astronomical pixel dimensions (e.g. 50,000 x 50,000) cause memory exhaustion and denial-of-service (DoS) when loaded into memory.
3. **Farmer Privacy Leaks (EXIF/GPS Data):** Modern smartphones embed precise GPS coordinates and device identifiers in EXIF metadata. Persisting or processing un-sanitized images risks exposing farmers' private field locations.
4. **Clickjacking & XSS:** Lack of HTTP security headers leaves web clients vulnerable to framing, MIME sniffing, and cross-site scripting.

## Decision
We implemented a multi-layered defense-in-depth security architecture in `backend/app/core/security.py`:
1. **Magic-Byte MIME Sniffing:**
   Strictly inspects binary file signatures (first 12 bytes) to verify genuine `image/jpeg` (`FF D8 FF`), `image/png` (`89 50 4E 47...`), or `image/webp` (`RIFF...WEBP`). Rejects forged payloads with `HTTP 415 Unsupported Media Type`.
2. **Dimension and Pixel Boundaries:**
   Restricts maximum image resolution to 4096 x 4096 pixels and caps total pixel count to 16,777,216 (16 MP). Exceeding these limits raises `HTTP 400 Bad Request`. Configured `Image.MAX_IMAGE_PIXELS` to prevent PIL decompression bomb memory spikes.
3. **EXIF and GPS Privacy Stripping:**
   Decodes and re-encodes uploaded images into sanitized pixel arrays, completely stripping GPS coordinates, device tags, and personal metadata before inference or hashing.
4. **OWASP Security Headers Middleware:**
   Injects standard defense headers into every HTTP response:
   - `X-Content-Type-Options: nosniff`
   - `X-Frame-Options: DENY`
   - `X-XSS-Protection: 1; mode=block`
   - `Referrer-Policy: strict-origin-when-cross-origin`
   - `Permissions-Policy: geolocation=(), microphone=(), camera=(self)`
5. **CORS & Rate Limiting Hardening:**
   Replaced wildcard methods/headers with an explicit whitelist (`GET`, `POST`, `OPTIONS`). Applied rate limiting via slowapi across `/predict` (5/min), `/feedback` (20/min), and `/history` (30/min).

## Consequences
- Protects the FastAPI backend from file-upload DoS, decompression bombs, and remote payload execution.
- Guarantees farmer privacy by permanently purging geographic coordinates before data persistence.
- Eliminates common web vulnerabilities flagged by automated penetration scanners.

