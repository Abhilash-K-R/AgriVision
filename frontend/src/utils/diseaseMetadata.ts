/**
 * Shared 10-class tomato disease metadata, display labels, and styling helpers.
 *
 * Centralizes tomato condition names and color treatments across ResultCard and
 * HistoryList so every disease renders uniformly without duplicating label maps.
 */

import type { DiseaseClass } from "../types/index.ts";

export interface DiseasePresentation {
  label: string;
  cardClass: string;
  badgeClass: string;
  category: string;
}

export const TOMATO_DISEASE_CLASSES: readonly DiseaseClass[] = [
  "healthy",
  "bacterial_spot",
  "early_blight",
  "late_blight",
  "leaf_mold",
  "septoria_leaf_spot",
  "spider_mites",
  "target_spot",
  "mosaic_virus",
  "yellow_leaf_curl_virus",
];

const DISEASE_PRESENTATIONS: Record<DiseaseClass, DiseasePresentation> = {
  healthy: {
    label: "Healthy",
    cardClass: "text-emerald-800 bg-emerald-50 ring-emerald-200",
    badgeClass: "bg-emerald-50 text-emerald-700 ring-emerald-200",
    category: "Healthy Reference",
  },
  bacterial_spot: {
    label: "Bacterial Spot",
    cardClass: "text-amber-800 bg-amber-50 ring-amber-200",
    badgeClass: "bg-amber-50 text-amber-800 ring-amber-200",
    category: "Bacterial",
  },
  early_blight: {
    label: "Early Blight",
    cardClass: "text-amber-800 bg-amber-50 ring-amber-200",
    badgeClass: "bg-amber-50 text-amber-800 ring-amber-200",
    category: "Fungal",
  },
  late_blight: {
    label: "Late Blight",
    cardClass: "text-red-800 bg-red-50 ring-red-200",
    badgeClass: "bg-red-50 text-red-700 ring-red-200",
    category: "Oomycete",
  },
  leaf_mold: {
    label: "Leaf Mold",
    cardClass: "text-amber-800 bg-amber-50 ring-amber-200",
    badgeClass: "bg-amber-50 text-amber-800 ring-amber-200",
    category: "Fungal",
  },
  septoria_leaf_spot: {
    label: "Septoria Leaf Spot",
    cardClass: "text-orange-800 bg-orange-50 ring-orange-200",
    badgeClass: "bg-orange-50 text-orange-800 ring-orange-200",
    category: "Fungal",
  },
  spider_mites: {
    label: "Spider Mites",
    cardClass: "text-orange-800 bg-orange-50 ring-orange-200",
    badgeClass: "bg-orange-50 text-orange-800 ring-orange-200",
    category: "Pest",
  },
  target_spot: {
    label: "Target Spot",
    cardClass: "text-amber-800 bg-amber-50 ring-amber-200",
    badgeClass: "bg-amber-50 text-amber-800 ring-amber-200",
    category: "Fungal",
  },
  mosaic_virus: {
    label: "Mosaic Virus",
    cardClass: "text-red-800 bg-red-50 ring-red-200",
    badgeClass: "bg-red-50 text-red-700 ring-red-200",
    category: "Viral",
  },
  yellow_leaf_curl_virus: {
    label: "Yellow Leaf Curl Virus",
    cardClass: "text-red-800 bg-red-50 ring-red-200",
    badgeClass: "bg-red-50 text-red-700 ring-red-200",
    category: "Viral",
  },
};

/**
 * Formats an internal snake_case disease key into a readable title-cased label.
 */
export function formatDiseaseLabel(diseaseKey: string | null | undefined): string {
  if (!diseaseKey) {
    return "Unknown";
  }
  const entry = DISEASE_PRESENTATIONS[diseaseKey as DiseaseClass];
  if (entry) {
    return entry.label;
  }
  return diseaseKey
    .split("_")
    .filter(Boolean)
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(" ");
}

/**
 * Resolves UI presentation metadata for a given disease class or rejected state.
 */
export function getDiseasePresentation(
  diseaseKey: string | null | undefined
): DiseasePresentation {
  if (!diseaseKey) {
    return {
      label: "Rejected",
      cardClass: "bg-slate-50 ring-slate-200",
      badgeClass: "bg-red-50 text-red-700 ring-red-200",
      category: "Out of Scope",
    };
  }
  return (
    DISEASE_PRESENTATIONS[diseaseKey as DiseaseClass] ?? {
      label: formatDiseaseLabel(diseaseKey),
      cardClass: "bg-slate-50 ring-slate-200",
      badgeClass: "bg-gray-50 text-gray-700 ring-gray-200",
      category: "Other",
    }
  );
}

export const TRUST_DISCLOSURES = {
  scopeNotice:
    "Tomato foliage only (10 conditions: 9 diseases/pests + healthy). Non-tomato plants and scans under 70% confidence are intentionally rejected.",
  privacyNotice:
    "Photos are stripped of EXIF/GPS location data, resized in memory, and never saved to disk or cloud storage. Only anonymous metadata is kept for up to 90 days.",
  advisoryDisclaimer:
    "Decision-support tool only — not a substitute for a certified agronomist or local agricultural extension officer. Verify symptoms before applying chemical treatments.",
  domainGapDisclosure:
    "Model trained on controlled PlantVillage lab backgrounds (95.4% validation accuracy, 87.0% leaf coverage @ 0.70). Outdoor shadows, glare, soil backgrounds, or blur lower prediction confidence.",
} as const;
