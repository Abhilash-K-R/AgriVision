# ADR 0024: Pre-Compression Upload Guard & Anonymous Session-Scoped History

## Status
Accepted (2026-12-28)

## Context
Two high-friction UX and privacy gaps were documented in `docs/LIMITATIONS.md`:
1. `CameraCapture.tsx` checked `file.size > 5 MB` *before* `compressImageForUpload()`, rejecting uncompressed `8–12 MB` smartphone photos upfront.
2. `GET /api/v1/history` returned a single global anonymous table across all visitors.

## Options Considered
1. **Pre-Validation Compression:**
   - *Option A (Chosen):* Run `prepareImageForSelection()` (`compressImageForUpload` + `25 MB` raw cap -> `5 MB` compressed check) immediately inside `handleFileChange`.
   - *Option B:* Increase backend `MAX_IMAGE_SIZE_MB` to `15 MB`. Rejected because sending 12 MB over rural 3G/4G breaks the `<2s` SLA and wastes bandwidth.
2. **Session-Scoped History:**
   - *Option A (Chosen):* Generate a random `agrivision_session_id` in browser `localStorage`, transmit via `X-Session-ID` header, store nullable indexed `predictions.session_id` (`a1f4c8e29b01`), and filter `/history` when present while preserving backwards-compatible unfiltered fallback when absent.
   - *Option B:* Require full user login/passwords. Rejected for v1/v1.2 to preserve zero-friction anonymous farmer access.

## Consequences
- `8–12 MB` camera photos compress smoothly to `~150 KB` before the `5 MB` guard.
- Each browser sees only its own scan history without creating user accounts or storing PII.
