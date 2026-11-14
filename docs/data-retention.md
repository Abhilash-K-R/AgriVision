# AgriVision: Data Retention & Privacy Policy 🛡️

**Effective Date:** November 2026  
**Document Version:** 1.0.0  
**Scope:** AgriVision Backend API, Inference Engine, and Neon PostgreSQL Storage Layer  

---

## 1. Executive Summary & Philosophy

AgriVision is designed with a strict **Privacy-by-Design** and **Data Minimization** philosophy. Farmers utilize AgriVision to detect tomato crop diseases from field photographs. Because agricultural photographs may inadvertently capture geographic coordinates, property landmarks, or proprietary crop data, AgriVision enforces rigid boundaries between ephemeral computational inference and long-term diagnostic analytics.

---

## 2. Core Privacy Tenet: Zero Raw Image Persistence

1. **Ephemeral In-Memory Processing:**
   - Uploaded leaf photographs are processed entirely in transient RAM buffers.
   - Images are evaluated for authentic MIME signatures, validated for pixel dimensions (≤ 4096px, ≤ 16MP), and stripped of all EXIF metadata (specifically GPS coordinates and camera serial numbers).
   - Once tensor preprocessing and ONNX Runtime inference complete, raw image bytes are **never written to persistent disk, object storage (S3/GCS), or database tables**.
   - Raw image memory buffers are immediately garbage-collected upon response transmission.

2. **Deduplication via Cryptographic Hashes:**
   - To detect redundant requests and prevent duplicate computation, AgriVision computes a one-way **SHA-256 hash** of the raw byte stream (`image_hash`).
   - The hash is mathematically irreversible and contains zero recoverable pixel or visual data.

---

## 3. Retained Data Entities & Schemas

AgriVision persists only anonymized diagnostic telemetry across two tables in PostgreSQL:

| Entity | Fields Retained | Purpose |
| :--- | :--- | :--- |
| **Prediction Metadata** | `id`, `disease_class`, `confidence`, `rejected`, `rejection_reason`, `care_advice`, `timestamp`, `image_hash` | Diagnostic tracking, `/history` query retrieval, and aggregate crop health analytics. |
| **Farmer Feedback** | `id`, `prediction_id`, `is_correct`, `notes`, `timestamp` | Model performance validation, false-positive auditing, and future transfer learning dataset prioritization. |

---

## 4. Retention Schedule & Automated Purge Policy

1. **Retention Window:**
   - All historical prediction and feedback metadata are retained for a maximum of **90 days** (`DATA_RETENTION_DAYS=90` in `backend/app/core/config.py`).
   - Records older than 90 days are permanently purged.

2. **Automated Purge Execution:**
   - Automated cleanup is managed by `backend/app/db/retention.py` (`purge_old_records()`).
   - The deletion executes an atomic transaction:
     ```sql
     DELETE FROM predictions WHERE timestamp < (NOW() - INTERVAL '90 days');
     ```
   - Because the `feedback` table references `predictions.id` via `ON DELETE CASCADE`, all corresponding feedback records are purged simultaneously, eliminating orphaned records.

3. **Storage Bounding:**
   - Enforcing a 90-day rolling window prevents unbounded table growth, index fragmentation, and unnecessary storage charges on serverless Neon PostgreSQL.

---

## 5. Regulatory & Compliance Alignment

- **GDPR Article 5(1)(e) (Storage Limitation):** Personal data is kept in a form that permits identification for no longer than is necessary for the purposes for which the personal data are processed.
- **Data Minimization:** No personal identifiers (names, emails, IP addresses, GPS coordinates) are persisted in the database.
- **Right to Erasure:** Because records are anonymous and decoupled from user accounts, retention windows automatically guarantee that operational telemetry does not persist indefinitely.

