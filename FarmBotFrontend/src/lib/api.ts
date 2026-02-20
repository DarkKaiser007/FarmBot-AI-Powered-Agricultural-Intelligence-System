import type { DetectionResponse, HealthResponse } from "./types";

const API_BASE = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

/**
 * POST /api/detect — upload an image for plant/disease detection.
 * Returns detections + an annotated base64 JPEG.
 */
export async function detectPlant(
  file: File,
  returnAnnotated = true,
): Promise<DetectionResponse> {
  const form = new FormData();
  form.append("file", file);

  const url = new URL("/api/detect", API_BASE);
  if (returnAnnotated) url.searchParams.set("return_annotated", "true");

  const res = await fetch(url.toString(), { method: "POST", body: form });

  if (!res.ok) {
    const text = await res.text().catch(() => "Unknown error");
    throw new Error(`Detection failed (${res.status}): ${text}`);
  }

  return res.json();
}

/**
 * GET /healthz — check backend readiness.
 */
export async function checkHealth(): Promise<HealthResponse> {
  const res = await fetch(`${API_BASE}/healthz`);
  if (!res.ok) throw new Error(`Health check failed (${res.status})`);
  return res.json();
}
