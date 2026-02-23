import type { AnalysisRequest, AnalysisResponse, DetectionResponse, HealthResponse, RpiStreamStatus } from "./types";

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

/**
 * URL of the RPi MJPEG stream (for use in <img src>).
 */
export const RPI_STREAM_URL = `${API_BASE}/rpi-stream`;

/**
 * GET /rpi-stream/capture — grab a single high-quality JPEG frame.
 * Returns a File object ready to be sent to the detection endpoint.
 */
export async function captureRpiFrame(): Promise<File> {
  const res = await fetch(`${API_BASE}/rpi-stream/capture`);
  if (!res.ok) {
    const text = await res.text().catch(() => "Unknown error");
    throw new Error(`RPi capture failed (${res.status}): ${text}`);
  }
  const blob = await res.blob();
  return new File([blob], "rpi-capture.jpg", { type: "image/jpeg" });
}

/**
 * GET /rpi-stream/status — RPi camera stream health info.
 */
export async function checkRpiStream(): Promise<RpiStreamStatus> {
  const res = await fetch(`${API_BASE}/rpi-stream/status`);
  if (!res.ok) throw new Error(`RPi stream status check failed (${res.status})`);
  return res.json();
}

/**
 * POST /api/analyze — combined AI analysis via Gemini.
 * Accepts optional NPK values and/or image detection summaries.
 */
export async function analyzeWithGemini(
  payload: AnalysisRequest,
): Promise<AnalysisResponse> {
  const res = await fetch(`${API_BASE}/api/analyze`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  if (!res.ok) {
    let msg = `Analysis failed (${res.status})`;
    try {
      const body = await res.json();
      if (body?.detail) {
        // FastAPI may return detail as a string or as an array of validation errors
        if (typeof body.detail === "string") {
          msg = body.detail;
        } else if (Array.isArray(body.detail)) {
          msg = body.detail.map((e: { msg?: string }) => e.msg ?? JSON.stringify(e)).join("; ");
        } else {
          msg = JSON.stringify(body.detail);
        }
      }
    } catch {
      // ignore parse error
    }
    throw new Error(msg);
  }

  return res.json();
}
