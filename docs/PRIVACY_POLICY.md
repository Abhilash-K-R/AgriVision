# AgriVision Privacy Policy

**Last Updated:** December 2026  
**Effective Scope:** AgriVision Web Application & Diagnostic API

---

## 1. Plain-English Summary

AgriVision was built using **Privacy-by-Design**. When you upload or photograph a tomato leaf:
- **No user account or login** is required.
- **No advertising trackers, profiling cookies, or third-party ad SDKs** are used.
- **Your photos are never saved.** Images stay strictly in temporary server memory during analysis and are discarded immediately after returning your diagnosis.
- **Location & camera metadata (EXIF/GPS) are stripped** automatically before analysis.

---

## 2. Information Processed vs. Retained

### A. Uploaded Photographs (Ephemeral Only)
1. **Client-Side Pre-Processing:** Before upload, your browser resizes large camera images locally on an HTML5 `<canvas>` (`<= 1024px`) to save mobile data.
2. **EXIF/GPS Removal:** Upon upload, the backend (`validate_and_strip_image`) re-encodes the image in memory to permanently remove camera serial numbers, timestamps, and GPS latitude/longitude coordinates.
3. **Zero Disk / Object Storage:** Raw photo bytes are never written to disk, Amazon S3, Google Cloud Storage, or database columns.

### B. Diagnostic & Feedback Metadata (Retained up to 90 Days)
Only anonymous analytical records are stored in PostgreSQL:
- Randomly generated `prediction_id` (UUID)
- Predicted tomato condition (`disease_class`), confidence score (`0.0–1.0`), and rejection status
- Care advice text delivered
- One-way SHA-256 fingerprint (`image_hash`) of the EXIF-stripped image (non-reversible)
- Optional anonymous feedback (`is_correct`, `notes`) submitted by the user

### C. Operational Telemetry
- Transient request IDs (`X-Request-ID`) appear in structured server logs for debugging errors and API performance.
- In-memory rate-limiting counters protect service availability against abuse.

---

## 3. Data Retention & Automatic Deletion

As specified in [`docs/data-retention.md`](data-retention.md), retained prediction and feedback metadata expire automatically after **90 days** (`DATA_RETENTION_DAYS=90`) using cascading database deletion (`purge_old_records()`).

---

## 4. Children & Sensitive Information

AgriVision is intended strictly for agricultural leaf screening. Do not upload photographs containing people, faces, personal identification documents, or sensitive farm financial records.
