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
