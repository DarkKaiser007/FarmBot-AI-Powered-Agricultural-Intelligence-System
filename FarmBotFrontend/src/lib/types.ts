/** Detection result from the API */
export interface Detection {
  label: string;
  plant: string;
  condition: string;
  confidence: number;
  cx: number | null;
  cy: number | null;
  w: number | null;
  h: number | null;
  angle: number | null;
}

/** POST /api/detect response */
export interface DetectionResponse {
  detections: Detection[];
  count: number;
  image_width: number;
  image_height: number;
  device: string;
  annotated_image?: string; // base64 JPEG when return_annotated=true
}

/** GET /healthz response */
export interface HealthResponse {
  status: string;
  model_loaded: boolean;
  device: string;
}

/** GET /api/classes response */
export interface ClassesResponse {
  classes: Record<number, string>;
  count: number;
}

/** GET /rpi-stream/status response */
export interface RpiStreamStatus {
  connected: boolean;
  rtsp_url: string;
  fps: number;
  last_error: string | null;
  clients: number;
}

// ── Soil / NPK Analysis ───────────────────────────────────────────────────────

/** Optional soil sensor inputs (all optional) */
export interface NpkInput {
  nitrogen?: number | null;
  phosphorus?: number | null;
  potassium?: number | null;
  electrical_conductivity?: number | null;
  moisture?: number | null;
  temperature?: number | null;
  ph?: number | null;
}

export type NutrientLevel = "Low" | "Normal" | "High" | "Not provided";

export interface NutrientStatus {
  value: number | null;
  level: NutrientLevel;
  note: string;
}

export interface NpkSummary {
  nitrogen: NutrientStatus;
  phosphorus: NutrientStatus;
  potassium: NutrientStatus;
  electrical_conductivity: NutrientStatus;
  moisture: NutrientStatus;
  temperature: NutrientStatus;
  ph: NutrientStatus;
  overall_note: string;
}

/** Simplified detection for the analysis endpoint */
export interface DetectionSummary {
  plant: string;
  condition: string;
  confidence: number;
}

/** POST /api/analyze request */
export interface AnalysisRequest {
  npk?: NpkInput | null;
  detections?: DetectionSummary[] | null;
}

/** POST /api/analyze response */
export interface AnalysisResponse {
  soil_health: string;
  plant_health: string;
  recommendations: string;
  npk_summary?: NpkSummary | null;
  sources_used: string[];
  is_fallback?: boolean;
}
