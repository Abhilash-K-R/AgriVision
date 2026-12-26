export type DiseaseClass =
  | "bacterial_spot"
  | "early_blight"
  | "healthy"
  | "late_blight"
  | "leaf_mold"
  | "septoria_leaf_spot"
  | "spider_mites"
  | "target_spot"
  | "mosaic_virus"
  | "yellow_leaf_curl_virus";

export interface DiagnosisResponse {
  prediction_id: string;
  disease_class: DiseaseClass | null;
  confidence: number | null;
  rejected: boolean;
  rejection_reason?: string | null;
  care_advice?: string | null;
  probabilities?: Record<string, number> | null;
  timestamp: string;
}

export interface PredictionHistoryItem {
  prediction_id: string;
  disease_class?: string | null;
  confidence?: number | null;
  rejected: boolean;
  timestamp: string;
  feedback_given?: boolean | null;
}

export interface PredictionHistoryResponse {
  predictions: PredictionHistoryItem[];
  total_count: number;
  page: number;
  page_size: number;
}

export interface ModelHealthInfo {
  loaded: boolean;
  checksum?: string | null;
  architecture: string;
  pre_warmed?: boolean;
}

export interface DatabaseHealthInfo {
  connected: boolean;
  latency_ms?: number | null;
}

export interface HealthResponse {
  status: string;
  version: string;
  environment: string;
  uptime_seconds: number;
  model_loaded: boolean;
  database_connected: boolean;
  model?: ModelHealthInfo | null;
  database?: DatabaseHealthInfo | null;
}

export interface FeedbackRequest {
  prediction_id: string;
  is_correct: boolean;
  notes?: string | null;
}

export interface AppError {
  message: string;
  code?: string;
  details?: unknown;
}
