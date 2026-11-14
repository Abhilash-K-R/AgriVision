import { CheckCircle2, Leaf, AlertTriangle, ThumbsUp, ThumbsDown, BarChart2 } from "lucide-react";
import { useState } from "react";
import type { DiagnosisResponse } from "../types";
import { api } from "../services/api";
import ErrorBanner from "./ErrorBanner";

interface Props {
  result: DiagnosisResponse;
  onFeedback?: () => void;
}

const diseaseStyles: Record<string, { label: string; color: string; badge: string }> = {
  healthy: {
    label: "Healthy",
    color: "text-emerald-800 bg-emerald-50 ring-emerald-200",
    badge: "bg-emerald-100 text-emerald-800",
  },
  early_blight: {
    label: "Early Blight",
    color: "text-amber-800 bg-amber-50 ring-amber-200",
    badge: "bg-amber-100 text-amber-800",
  },
  late_blight: {
    label: "Late Blight",
    color: "text-red-800 bg-red-50 ring-red-200",
    badge: "bg-red-100 text-red-800",
  },
};

export function ResultCard({ result, onFeedback }: Props) {
  const [feedbackSent, setFeedbackSent] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [showProbabilities, setShowProbabilities] = useState(false);

  const isRejected = result.rejected;
  const disease = result.disease_class ?? null;
  const style = disease ? diseaseStyles[disease] : null;
  const confidence = result.confidence;
  const probabilities = result.probabilities ?? null;

  const submitFeedback = async (isCorrect: boolean) => {
    setLoading(true);
    setError(null);
    try {
      await api.feedback({
        prediction_id: result.prediction_id,
        is_correct: isCorrect,
      });
      setFeedbackSent(true);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Failed to submit feedback");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="card shadow-md border border-slate-100">
      {error && <ErrorBanner message={error} onDismiss={() => setError(null)} />}

      <div className="flex items-start gap-3">
        {isRejected ? (
          <AlertTriangle className="h-6 w-6 text-amber-600 mt-0.5 flex-shrink-0" />
        ) : disease === "healthy" ? (
          <CheckCircle2 className="h-6 w-6 text-emerald-600 mt-0.5 flex-shrink-0" />
        ) : (
          <AlertTriangle className="h-6 w-6 text-red-600 mt-0.5 flex-shrink-0" />
        )}
        <div className="flex-1">
          <div className="flex items-center gap-2">
            <h2 className="text-lg font-semibold text-text">
              {isRejected
                ? "Not a Tomato Plant / Inconclusive"
                : disease === "healthy"
                ? "Healthy Tomato Plant"
                : "Tomato Disease Detected"}
            </h2>
            <span
              className={`text-xs px-2 py-0.5 rounded-full font-medium ${
                isRejected
                  ? "bg-amber-100 text-amber-800"
                  : disease === "healthy"
                  ? "bg-emerald-100 text-emerald-800"
                  : "bg-red-100 text-red-800"
              }`}
            >
              {isRejected
                ? "Tomato Only"
                : disease === "healthy"
                ? "No Disease Detected"
                : "Treatment Required"}
            </span>
          </div>
          <p className="text-xs text-text-secondary mt-0.5">
            {new Date(result.timestamp).toLocaleString()}
          </p>
        </div>
      </div>

      {/* Primary Diagnosis & Confidence */}
      <div className="mt-4 grid gap-3 sm:grid-cols-2">
        <div className={`rounded-xl ring-1 p-4 ${style?.color ?? "bg-slate-50 ring-slate-200"}`}>
          <div className="flex items-center gap-2">
            <Leaf className="h-4 w-4" />
            <span className="text-xs font-semibold uppercase tracking-wider text-text-secondary">
              {isRejected
                ? "Plant Verification"
                : disease === "healthy"
                ? "Plant Health Condition"
                : "Identified Tomato Disease"}
            </span>
          </div>
          <p className="mt-1 text-xl font-bold capitalize">
            {isRejected
              ? "Unverified Leaf"
              : disease === "healthy"
              ? "Good Condition (Healthy)"
              : disease?.replace("_", " ") ?? "Unknown Disease"}
          </p>
          {isRejected && (
            <p className="text-xs text-amber-800 mt-1">
              AgriVision only proceeds with verified tomato plants.
            </p>
          )}
        </div>

        <div className="rounded-xl bg-slate-50 ring-1 ring-slate-200 p-4">
          <div className="flex justify-between items-center">
            <span className="text-xs font-semibold uppercase tracking-wider text-text-secondary">
              Confidence Score
            </span>
            <span className="text-xs text-text-secondary">
              Threshold: 70%
            </span>
          </div>
          <div className="mt-2 flex items-end gap-2">
            <p className="text-2xl font-bold">
              {confidence !== null ? Math.round(confidence * 100) : 0}%
            </p>
            <div className="mb-1.5 h-2.5 flex-1 rounded-full bg-slate-200 overflow-hidden">
              <div
                className={`h-full transition-all duration-500 ${
                  isRejected ? "bg-amber-500" : "bg-emerald-600"
                }`}
                style={{ width: `${Math.max(0, Math.min(100, (confidence ?? 0) * 100))}%` }}
              />
            </div>
          </div>
          <p className="text-xs text-text-secondary mt-1">
            {isRejected
              ? "Below certainty threshold — please verify this is a tomato leaf."
              : "High-confidence tomato leaf assessment."}
          </p>
        </div>
      </div>

      {/* Probabilities Breakdown Toggle */}
      {probabilities && (
        <div className="mt-3">
          <button
            onClick={() => setShowProbabilities(!showProbabilities)}
            className="text-xs text-primary hover:underline flex items-center gap-1 font-medium"
          >
            <BarChart2 className="w-3.5 h-3.5" />
            {showProbabilities ? "Hide Probability Breakdown" : "View Full Probability Distribution"}
          </button>

          {showProbabilities && (
            <div className="mt-2 p-3 bg-slate-50 rounded-lg border border-slate-200 text-xs space-y-2">
              {Object.entries(probabilities).map(([cls, prob]) => (
                <div key={cls} className="space-y-1">
                  <div className="flex justify-between">
                    <span className="capitalize font-medium text-slate-700">{cls.replace("_", " ")}</span>
                    <span className="font-semibold text-slate-800">{(prob * 100).toFixed(1)}%</span>
                  </div>
                  <div className="h-1.5 w-full bg-slate-200 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-primary"
                      style={{ width: `${prob * 100}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Rejection / Non-Tomato Notice */}
      {isRejected && (
        <div className="mt-4 rounded-xl border border-amber-300 bg-amber-50 p-4 text-xs text-amber-950 leading-relaxed shadow-sm">
          <div className="flex items-center gap-1.5 font-bold text-amber-900 text-sm">
            <AlertTriangle className="h-4 w-4" />
            <span>Tomato Plant Verification Notice</span>
          </div>
          <p className="mt-1 font-medium">
            {result.rejection_reason ??
              "This image could not be verified as a tomato leaf with sufficient certainty."}
          </p>
          <p className="mt-2 text-[11px] text-amber-800 border-t border-amber-200/80 pt-2">
            <strong>Important:</strong> AgriVision exclusively analyzes tomato plants. Non-tomato crops (e.g. potato, pepper, weeds) are intentionally rejected to prevent misdiagnoses. Please provide a clear, well-lit photograph of a single tomato leaf to proceed.
          </p>
        </div>
      )}

      {/* Actionable Next Steps & Treatment (Only when verified tomato plant) */}
      {!isRejected && result.care_advice && (
        <div
          className={`mt-4 rounded-xl p-4 text-sm ring-1 ${
            disease === "healthy"
              ? "bg-emerald-50/80 ring-emerald-200"
              : "bg-red-50/80 ring-red-200"
          }`}
        >
          <div className="flex items-center justify-between mb-1">
            <p
              className={`font-semibold ${
                disease === "healthy" ? "text-emerald-950" : "text-red-950"
              }`}
            >
              {disease === "healthy"
                ? "Routine Plant Maintenance"
                : "Next Steps & Actionable Treatment"}
            </p>
            <span
              className={`text-[10px] px-2 py-0.5 rounded font-medium ${
                disease === "healthy"
                  ? "bg-emerald-200 text-emerald-900"
                  : "bg-red-200 text-red-900"
              }`}
            >
              {disease === "healthy" ? "Prevention" : "Immediate Action"}
            </span>
          </div>
          <p
            className={`whitespace-pre-wrap text-xs sm:text-sm leading-relaxed ${
              disease === "healthy" ? "text-emerald-900" : "text-red-900"
            }`}
          >
            {result.care_advice}
          </p>
        </div>
      )}

      {/* Feedback Section */}
      <div className="mt-5 pt-4 border-t border-slate-100 flex flex-wrap items-center justify-between gap-3">
        {!feedbackSent ? (
          <div className="flex items-center gap-2">
            <span className="text-xs text-text-secondary">Was this diagnosis helpful?</span>
            <button
              onClick={() => submitFeedback(true)}
              disabled={loading}
              className="btn-secondary py-1 px-2.5 text-xs flex items-center gap-1 hover:text-emerald-700"
            >
              <ThumbsUp className="h-3.5 w-3.5" />
              Yes
            </button>
            <button
              onClick={() => submitFeedback(false)}
              disabled={loading}
              className="btn-secondary py-1 px-2.5 text-xs flex items-center gap-1 hover:text-red-700"
            >
              <ThumbsDown className="h-3.5 w-3.5" />
              No
            </button>
          </div>
        ) : (
          <div className="text-xs text-emerald-700 font-medium">
            ✓ Feedback saved to continuous learning database.
          </div>
        )}

        {onFeedback && (
          <button onClick={onFeedback} className="btn-secondary py-1 px-3 text-xs">
            Scan Another Leaf
          </button>
        )}
      </div>
    </div>
  );
}
