# ADR 0020: Trust, Privacy Disclosures, and Agricultural Advisory Disclaimers

## Status
Accepted

## Context
As an agricultural AI screening tool, AgriVision outputs disease classifications and chemical/cultural treatment suggestions that could influence a farmer's field actions. Relying purely on hidden backend privacy controls (`EXIF/GPS` stripping, ephemeral image processing, 90-day DB retention) without explicit user-facing disclosures creates legal, safety, and trust gaps:
1. Farmers do not know whether their farm photos or GPS locations are stored on remote servers.
2. Users might mistake an automated 81.5%-validated computer vision screening score for certified agronomic authority or attempt to scan non-tomato crops.

## Decisions
1. **Formal Legal & Privacy Policies (`docs/PRIVACY_POLICY.md`, `docs/TERMS_AND_DISCLAIMER.md`):** Authored plain-English Privacy Policy and Terms & Agricultural Disclaimer aligning strictly with implemented code guarantees (EXIF/GPS stripping, zero raw photo storage, 90-day retention purge, decision-support-only scope, tomato-only constraint, and Lab-to-Farm Domain Gap disclosure).
2. **In-App Transparency (`diseaseMetadata.ts`, `About.tsx`, `App.tsx`):** Centralized `TRUST_DISCLOSURES` and surfaced the supported 10-class tomato taxonomy, zero-storage privacy pledge, Lab-to-Farm Domain Gap explanation, and certified-agronomist verification disclaimer in `About.tsx` plus a persistent subtle footer link across all routes.

## Consequences

### Positive
- **Product Safety & Liability Mitigation:** Clearly sets expectations that AI suggestions are assistive screening guidance, not a licensed prescription.
- **Privacy Transparency:** Proactively communicates GPS/EXIF removal and zero photo persistence to build user confidence.
- **Single Source of Truth:** Keeping disclosures in `TRUST_DISCLOSURES` allows automated tests in `frontend.test.ts` to guard legal/safety copy against accidental deletion.

### Trade-offs
- Adding a compact persistent footer slightly reduces vertical viewport height (~24px) above the bottom mobile nav, which is negligible on modern smartphones and avoids obstructive modal popups.
