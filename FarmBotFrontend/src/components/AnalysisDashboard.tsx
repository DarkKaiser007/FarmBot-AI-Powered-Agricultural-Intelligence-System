import { useEffect, useRef } from "react";
import {
  Radar,
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Cell,
  ReferenceLine,
  ComposedChart,
  LabelList,
} from "recharts";
import { Info, Sparkles, Leaf, Microscope, CheckCircle2 } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";
import { cn } from "@/lib/utils";
import type { AnalysisResponse, Detection, NutrientLevel } from "@/lib/types";

// ── Field metadata (mirrors backend thresholds) ───────────────────────────────

const FIELD_META = [
  { key: "nitrogen",               label: "N",    fullLabel: "Nitrogen",         unit: "ppm", displayMax: 100,  normalMin: 25,  normalMax: 50 },
  { key: "phosphorus",             label: "P",    fullLabel: "Phosphorus",       unit: "ppm", displayMax: 60,   normalMin: 15,  normalMax: 30 },
  { key: "potassium",              label: "K",    fullLabel: "Potassium",        unit: "ppm", displayMax: 300,  normalMin: 100, normalMax: 200 },
  { key: "electrical_conductivity",label: "EC",   fullLabel: "Elect. Cond.",     unit: "dS/m",displayMax: 5,    normalMin: 0.8, normalMax: 2.5 },
  { key: "moisture",               label: "H₂O",  fullLabel: "Moisture",         unit: "%",   displayMax: 100,  normalMin: 20,  normalMax: 60 },
  { key: "temperature",            label: "Temp", fullLabel: "Temperature",      unit: "°C",  displayMax: 50,   normalMin: 10,  normalMax: 30 },
  { key: "ph",                     label: "pH",   fullLabel: "pH",               unit: "",    displayMax: 14,   normalMin: 6,   normalMax: 7.5 },
];

const LEVEL_COLOR: Record<NutrientLevel, string> = {
  "Low":          "#eab308",
  "Normal":       "#22c55e",
  "High":         "#ef4444",
  "Not provided": "#6b7280",
};

const LEVEL_BG: Record<NutrientLevel, string> = {
  "Low":          "bg-yellow-500/20 text-yellow-400 border-yellow-500/40",
  "Normal":       "bg-green-500/20  text-green-400  border-green-500/40",
  "High":         "bg-red-500/20    text-red-400    border-red-500/40",
  "Not provided": "bg-muted/40      text-muted-foreground border-muted/40",
};

// ── Props ─────────────────────────────────────────────────────────────────────

interface AnalysisDashboardProps {
  analysisResult: AnalysisResponse;
  detections: Detection[] | null;
}

// ── Typed chart item shape ───────────────────────────────────────────────────

interface SoilChartItem {
  fullLabel: string;
  label: string;
  unit: string;
  value: number;
  valueLabel: string;
  pct: number;
  level: NutrientLevel;
  normalMin: number;
  normalMax: number;
  normalMinPct: number;
  normalMaxPct: number;
  displayMax: number;
}

// ── Helpers ───────────────────────────────────────────────────────────────────

/** Clamp + normalise a value to 0-100 within displayMax */
function normalise(value: number, displayMax: number): number {
  return Math.min(100, Math.max(0, (value / displayMax) * 100));
}

// ── Custom Tooltip ────────────────────────────────────────────────────────────

function SoilTooltip({ active, payload }: { active?: boolean; payload?: { payload: { fullLabel: string; value: number; unit: string; level: NutrientLevel; normalMin: number; normalMax: number } }[] }) {
  if (!active || !payload?.length) return null;
  const d = payload[0].payload;
  return (
    <div className="rounded-lg border border-border bg-card px-3 py-2 text-xs shadow-lg">
      <p className="font-semibold text-foreground">{d.fullLabel}</p>
      <p className="text-muted-foreground">Value: <span className="text-foreground font-medium">{d.value} {d.unit}</span></p>
      <p className="text-muted-foreground">Normal: {d.normalMin}–{d.normalMax} {d.unit}</p>
      <Badge variant="outline" className={cn("mt-1 text-[0.6rem]", LEVEL_BG[d.level])}>{d.level}</Badge>
    </div>
  );
}

function DetectionTooltip({ active, payload }: { active?: boolean; payload?: { payload: { plant: string; condition: string; pct: number } }[] }) {
  if (!active || !payload?.length) return null;
  const d = payload[0].payload;
  return (
    <div className="rounded-lg border border-border bg-card px-3 py-2 text-xs shadow-lg">
      <p className="font-semibold text-foreground">{d.plant}</p>
      <p className="text-muted-foreground">{d.condition}</p>
      <p className="text-muted-foreground">Confidence: <span className="text-foreground font-medium">{d.pct.toFixed(1)}%</span></p>
    </div>
  );
}

// ── Main component ────────────────────────────────────────────────────────────

export function AnalysisDashboard({ analysisResult, detections }: AnalysisDashboardProps) {
  const ref = useRef<HTMLDivElement>(null);

  // Scroll into view when result arrives
  useEffect(() => {
    ref.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  }, [analysisResult]);

  const { npk_summary, soil_health, plant_health, recommendations, sources_used, is_fallback } = analysisResult;

  // ── Soil parameter chart data ──────────────────────────────────
  const soilChartData: SoilChartItem[] = FIELD_META.reduce<SoilChartItem[]>((acc, f) => {
    if (!npk_summary) return acc;
    const status = npk_summary[f.key as keyof typeof npk_summary];
    if (!status || typeof status !== "object" || !("level" in status)) return acc;
    const s = status as { level: NutrientLevel; value: number | null };
    if (s.value === null) return acc;
    acc.push({
      fullLabel: f.fullLabel,
      label: f.label,
      unit: f.unit,
      value: s.value,
      valueLabel: s.value + (f.unit ? ` ${f.unit}` : ""),
      pct: normalise(s.value, f.displayMax),
      level: s.level,
      normalMin: f.normalMin,
      normalMax: f.normalMax,
      normalMinPct: normalise(f.normalMin, f.displayMax),
      normalMaxPct: normalise(f.normalMax, f.displayMax),
      displayMax: f.displayMax,
    });
    return acc;
  }, []);

  // ── Radar chart data ──────────────────────────────────────────
  const radarData = soilChartData.map((d) => ({
    subject: d.label,
    value: d.pct,
    fullMark: 100,
  }));

  // ── Detection chart data ───────────────────────────────────────
  const detectionData = (detections ?? []).slice(0, 8).map((d) => ({
    plant: d.plant.length > 16 ? d.plant.slice(0, 14) + "…" : d.plant,
    condition: d.condition,
    pct: d.confidence * 100,
  }));

  const hasCharts = soilChartData.length > 0;
  const hasDetections = detectionData.length > 0;

  return (
    <div ref={ref} className="w-full flex flex-col gap-4 pt-2">
      {/* ── Section header ────────────────────────────────────── */}
      <div className="flex items-center justify-between flex-wrap gap-2">
        <div className="flex items-center gap-2">
          <Sparkles className="size-5 text-primary" aria-hidden="true" />
          <h2 className="text-base font-semibold tracking-tight">
            {is_fallback ? "Rule-Based Analysis" : "AI Analysis Dashboard"}
          </h2>
          {is_fallback && (
            <Badge variant="outline" className="text-[0.65rem] border-yellow-500/40 text-yellow-400 bg-yellow-500/10 gap-1">
              <Info className="size-3" aria-hidden="true" />
              Offline mode
            </Badge>
          )}
        </div>
        <div className="flex gap-1.5 flex-wrap">
          {sources_used.map((s) => (
            <Badge key={s} variant="outline" className="text-[0.65rem] border-primary/30 text-primary/70">
              {s === "npk" ? "🌿 Soil Data" : "📸 Image"}
            </Badge>
          ))}
        </div>
      </div>

      {is_fallback && (
        <div className="flex items-start gap-2 rounded-lg border border-yellow-500/40 bg-yellow-500/10 px-3 py-2 text-xs text-yellow-400">
          <Info className="size-3.5 mt-0.5 shrink-0" aria-hidden="true" />
          AI unavailable (quota or network issue) — showing rule-based analysis from your entered values.
        </div>
      )}

      {/* ── Row 1: Radar (full-width) ──────────────────────── */}
      {hasCharts && radarData.length >= 3 && (
        <Card>
          <CardHeader className="pb-0">
            <CardTitle className="text-xs uppercase tracking-wide text-primary/70">Soil Parameter Radar</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col md:flex-row items-center gap-4">
            <div className="flex-1 min-w-0">
              <ResponsiveContainer width="100%" height={300}>
                <RadarChart data={radarData} margin={{ top: 20, right: 50, bottom: 20, left: 50 }}>
                  <PolarGrid stroke="rgba(255,255,255,0.12)" />
                  <PolarAngleAxis
                    dataKey="subject"
                    tick={{ fill: "#a1a1aa", fontSize: 12, fontWeight: 600 }}
                  />
                  <PolarRadiusAxis
                    angle={90}
                    domain={[0, 100]}
                    tick={{ fill: "#71717a", fontSize: 9 }}
                    tickCount={4}
                  />
                  <Radar
                    name="Value"
                    dataKey="value"
                    stroke="#22c55e"
                    fill="#22c55e"
                    fillOpacity={0.30}
                    strokeWidth={2}
                    isAnimationActive={true}
                  />
                </RadarChart>
              </ResponsiveContainer>
            </div>
            {/* Side legend */}
            <div className="flex flex-col gap-2 min-w-[140px] shrink-0">
              <p className="text-[0.65rem] text-muted-foreground mb-1">% of display scale</p>
              {soilChartData.map((d) => (
                <div key={d.label} className="flex items-center justify-between gap-3">
                  <span className="text-[0.7rem] text-muted-foreground">{d.fullLabel}</span>
                  <div className="flex items-center gap-1.5">
                    <div
                      className="h-1.5 rounded-full"
                      style={{ width: `${Math.max(4, d.pct * 0.6)}px`, background: LEVEL_COLOR[d.level] }}
                    />
                    <span className="text-[0.7rem] font-medium" style={{ color: LEVEL_COLOR[d.level] }}>
                      {d.pct.toFixed(0)}%
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* ── Row 2: Soil bar + Detection side by side ──────────── */}
      {(hasCharts || hasDetections) && (
        <div className={cn("grid gap-4", hasCharts && hasDetections ? "grid-cols-1 lg:grid-cols-2" : "grid-cols-1")}>

          {/* Soil horizontal bar chart */}
          {hasCharts && (
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-xs uppercase tracking-wide text-primary/70">Soil Readings vs Normal Range</CardTitle>
              </CardHeader>
              <CardContent className="pr-2">
                <ResponsiveContainer width="100%" height={soilChartData.length * 44 + 20}>
                  <ComposedChart
                    layout="vertical"
                    data={soilChartData}
                    margin={{ top: 4, right: 64, bottom: 4, left: 8 }}
                  >
                    <CartesianGrid horizontal={false} stroke="rgba(255,255,255,0.06)" />
                    <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 10, fill: "#71717a" }} tickFormatter={(v: number) => `${v}%`} />
                    <YAxis
                      type="category"
                      dataKey="fullLabel"
                      width={100}
                      tick={{ fontSize: 11, fill: "#a1a1aa" }}
                    />
                    <Tooltip content={<SoilTooltip />} />
                    {soilChartData.map((d) => (
                      <ReferenceLine
                        key={`ref-${d.label}`}
                        x={d.normalMinPct}
                        stroke="rgba(34,197,94,0.30)"
                        strokeWidth={1.5}
                        strokeDasharray="4 3"
                      />
                    ))}
                    {soilChartData.map((d) => (
                      <ReferenceLine
                        key={`ref-max-${d.label}`}
                        x={d.normalMaxPct}
                        stroke="rgba(34,197,94,0.30)"
                        strokeWidth={1.5}
                        strokeDasharray="4 3"
                      />
                    ))}
                    <Bar dataKey="pct" radius={[0, 4, 4, 0]} maxBarSize={22}>
                      {soilChartData.map((entry) => (
                        <Cell key={entry.label} fill={LEVEL_COLOR[entry.level]} fillOpacity={0.85} />
                      ))}
                      <LabelList
                        dataKey="valueLabel"
                        position="right"
                        style={{ fontSize: 10, fill: "#a1a1aa" }}
                      />
                    </Bar>
                  </ComposedChart>
                </ResponsiveContainer>
                <div className="flex gap-3 justify-center flex-wrap mt-2">
                  {(["Low", "Normal", "High"] as NutrientLevel[]).map((l) => (
                    <span key={l} className="flex items-center gap-1 text-[0.65rem] text-muted-foreground">
                      <span className="inline-block size-2 rounded-full" style={{ background: LEVEL_COLOR[l] }} />
                      {l}
                    </span>
                  ))}
                  <span className="flex items-center gap-1 text-[0.65rem] text-muted-foreground">
                    <span className="inline-block w-4 border-t border-dashed border-green-500/50" />
                    Normal zone
                  </span>
                </div>
              </CardContent>
            </Card>
          )}

          {/* Detection confidence chart */}
          {hasDetections && (
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-xs uppercase tracking-wide text-primary/70">Detection Confidence</CardTitle>
              </CardHeader>
              <CardContent className="pr-2">
                <ResponsiveContainer width="100%" height={Math.max(180, detectionData.length * 44 + 20)}>
                  <BarChart
                    layout="vertical"
                    data={detectionData}
                    margin={{ top: 4, right: 52, bottom: 4, left: 8 }}
                  >
                    <CartesianGrid horizontal={false} stroke="rgba(255,255,255,0.06)" />
                    <XAxis type="number" domain={[0, 100]} tickFormatter={(v: number) => `${v}%`} tick={{ fontSize: 10, fill: "#71717a" }} />
                    <YAxis type="category" dataKey="plant" width={100} tick={{ fontSize: 11, fill: "#a1a1aa" }} />
                    <Tooltip content={<DetectionTooltip />} />
                    <Bar dataKey="pct" radius={[0, 4, 4, 0]} maxBarSize={22}>
                      {detectionData.map((entry, i) => (
                        <Cell key={i} fill={entry.pct >= 80 ? "#22c55e" : entry.pct >= 50 ? "#eab308" : "#ef4444"} fillOpacity={0.85} />
                      ))}
                      <LabelList dataKey="pct" position="right" formatter={(v: unknown) => typeof v === "number" ? `${v.toFixed(0)}%` : ""} style={{ fontSize: 10, fill: "#a1a1aa" }} />
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
                <div className="flex gap-3 justify-center flex-wrap mt-2">
                  {([[">= 80%", "#22c55e"], [">= 50%", "#eab308"], ["< 50%", "#ef4444"]] as [string, string][]).map(([label, color]) => (
                    <span key={label} className="flex items-center gap-1 text-[0.65rem] text-muted-foreground">
                      <span className="inline-block size-2 rounded-full" style={{ background: color }} />
                      {label}
                    </span>
                  ))}
                </div>
              </CardContent>
            </Card>
          )}
        </div>
      )}

      {/* ── NPK level badges row (compact) ────────────────────── */}
      {npk_summary && soilChartData.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {soilChartData.map((d) => (
            <div key={d.label} className={cn("flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[0.7rem] font-medium", LEVEL_BG[d.level])}>
              <span>{d.fullLabel}</span>
              <span className="opacity-60">·</span>
              <span>{d.level}</span>
            </div>
          ))}
        </div>
      )}

      <Separator />

      {/* ── Analysis text row ─────────────────────────────────── */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <AnalysisCard
          icon={<Leaf className="size-4 text-green-400" aria-hidden="true" />}
          title="Soil Health"
          content={soil_health}
          accent="border-green-500/30"
        />
        <AnalysisCard
          icon={<Microscope className="size-4 text-blue-400" aria-hidden="true" />}
          title="Plant Health"
          content={plant_health}
          accent="border-blue-500/30"
        />
        <AnalysisCard
          icon={<CheckCircle2 className="size-4 text-primary" aria-hidden="true" />}
          title="Recommendations"
          content={recommendations}
          accent="border-primary/30"
        />
      </div>
    </div>
  );
}

// ── Sub-component ─────────────────────────────────────────────────────────────

function AnalysisCard({ icon, title, content, accent }: { icon: React.ReactNode; title: string; content: string; accent: string }) {
  return (
    <Card className={cn("border", accent)}>
      <CardHeader className="pb-2">
        <CardTitle className="flex items-center gap-2 text-sm text-foreground/80">
          {icon}
          {title}
        </CardTitle>
      </CardHeader>
      <CardContent>
        <p className="text-xs text-muted-foreground leading-relaxed whitespace-pre-wrap">{content}</p>
      </CardContent>
    </Card>
  );
}
