import type {
  DiagnosisResponse,
  FeedbackRequest,
  HealthResponse,
  PredictionHistoryResponse,
} from "../types/index.ts";
import { compressImageForUpload } from "../utils/imageCompressor.ts";
import { getOrCreateSessionId } from "../utils/session.ts";

const API_BASE =
  typeof import.meta.env !== "undefined" && import.meta.env.VITE_API_URL
    ? import.meta.env.VITE_API_URL
    : "http://localhost:8000";
const API_PREFIX = "/api/v1";

// Simple error class for API errors
export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
    this.name = "ApiError";
  }
}

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let msg = `API error ${res.status}`;
    try {
      const data = await res.json();
      msg = (data?.detail ?? data?.message) || msg;
    } catch {
      // ignore parse errors
    }
    throw new ApiError(res.status, msg);
  }
  return (await res.json()) as T;
}

export const api = {
  async health(): Promise<HealthResponse> {
    const res = await fetch(`${API_BASE}${API_PREFIX}/health`, {
      method: "GET",
      credentials: "omit",
    });
    return handleResponse<HealthResponse>(res);
  },

  async predict(imageFile: File): Promise<DiagnosisResponse> {
    const compressed = await compressImageForUpload(imageFile);
    const form = new FormData();
    form.append("image", compressed);

    const sessionId = getOrCreateSessionId();
    const headers: Record<string, string> = sessionId
      ? { "X-Session-ID": sessionId }
      : {};

    const res = await fetch(`${API_BASE}${API_PREFIX}/predict`, {
      method: "POST",
      headers,
      body: form,
      credentials: "omit",
    });
    return handleResponse<DiagnosisResponse>(res);
  },

  async feedback(payload: FeedbackRequest): Promise<{ message: string }> {
    const res = await fetch(`${API_BASE}${API_PREFIX}/feedback`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
      credentials: "omit",
    });
    return handleResponse<{ message: string }>(res);
  },

  async history(page = 1, pageSize = 20): Promise<PredictionHistoryResponse> {
    const sessionId = getOrCreateSessionId();
    const headers: Record<string, string> = sessionId
      ? { "X-Session-ID": sessionId }
      : {};

    const res = await fetch(
      `${API_BASE}${API_PREFIX}/history?page=${page}&page_size=${pageSize}`,
      { method: "GET", headers, credentials: "omit" }
    );
    return handleResponse<PredictionHistoryResponse>(res);
  },
};
