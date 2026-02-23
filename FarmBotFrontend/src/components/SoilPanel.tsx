import { useState } from "react";
import { FlaskConical, Sprout, Sparkles, Loader2, AlertTriangle, ChevronDown, ChevronUp, Info } from "lucide-react";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";
import type { AnalysisResponse, Detection, NutrientLevel } from "@/lib/types";

// ── Props ─────────────────────────────────────────────────────────────────────

interface SoilPanelProps {
  detections: Detection[] | null;
  onAnalyze: (npk: { nitrogen?: number | null; phosphorus?: number | null; potassium?: number | null }) => Promise<void>;
  isAnalyzing: boolean;
  analysisResult: AnalysisResponse | null;
  analysisError: string | null;
}

// ── NPK field config ──────────────────────────────────────────────────────────

const SOIL_FIELDS = [
  {
    key: "nitrogen",
    label: "Nitrogen (N)",
    unit: "ppm",
    placeholder: "e.g. 30",
    color: "text-green-400",
    icon: <FlaskConical className="size-3.5 text-green-400" aria-hidden="true" />,
    min: 0, max: 10000, step: 0.1,
  },
  {
    key: "phosphorus",
    label: "Phosphorus (P)",
    unit: "ppm",
    placeholder: "e.g. 20",
    color: "text-blue-400",
    icon: <FlaskConical className="size-3.5 text-blue-400" aria-hidden="true" />,
    min: 0, max: 10000, step: 0.1,
  },
  {
    key: "potassium",
    label: "Potassium (K)",
    unit: "ppm",
    placeholder: "e.g. 150",
    color: "text-purple-400",
    icon: <FlaskConical className="size-3.5 text-purple-400" aria-hidden="true" />,
    min: 0, max: 10000, step: 0.1,
  },
  {
    key: "electrical_conductivity",
    label: "Electrical Conductivity",
    unit: "dS/m",
    placeholder: "e.g. 1.2",
    color: "text-yellow-400",
    icon: <FlaskConical className="size-3.5 text-yellow-400" aria-hidden="true" />,
    min: 0, max: 100, step: 0.01,
  },
  {
    key: "moisture",
    label: "Moisture",
    unit: "%",
    placeholder: "e.g. 40",
    color: "text-cyan-400",
    icon: <FlaskConical className="size-3.5 text-cyan-400" aria-hidden="true" />,
    min: 0, max: 100, step: 0.1,
  },
  {
    key: "temperature",
    label: "Temperature",
    unit: "°C",
    placeholder: "e.g. 22",
    color: "text-orange-400",
    icon: <FlaskConical className="size-3.5 text-orange-400" aria-hidden="true" />,
    min: -50, max: 100, step: 0.1,
  },
  {
    key: "ph",
    label: "pH",
    unit: "",
    placeholder: "e.g. 6.8",
    color: "text-rose-400",
    icon: <FlaskConical className="size-3.5 text-rose-400" aria-hidden="true" />,
    min: 0, max: 14, step: 0.01,
  },
] as const;

const LEVEL_BADGE: Record<NutrientLevel, string> = {
  "Low":          "bg-yellow-500/20 text-yellow-400 border-yellow-500/40",
  "Normal":       "bg-green-500/20  text-green-400  border-green-500/40",
  "High":         "bg-red-500/20    text-red-400    border-red-500/40",
  "Not provided": "bg-muted/40      text-muted-foreground border-muted/40",
};

// ── Component ─────────────────────────────────────────────────────────────────

export function SoilPanel({
  detections,
  onAnalyze,
  isAnalyzing,
  analysisResult,
  analysisError,
}: SoilPanelProps) {
  const [soilValues, setSoilValues] = useState<Record<string, string>>(
    Object.fromEntries(SOIL_FIELDS.map((f) => [f.key, ""]))
  );
  const [inputErrors, setInputErrors] = useState<Record<string, string>>({});
  const [showResults, setShowResults] = useState(true);

  /* ── Input validation ───────────────────────────────────────── */
  const validate = (): boolean => {
    const errs: Record<string, string> = {};
    for (const field of SOIL_FIELDS) {
      const raw = soilValues[field.key].trim();
      if (raw === "") continue;
      const n = Number(raw);
      if (isNaN(n))         { errs[field.key] = "Must be a number."; continue; }
      if (n < field.min)    { errs[field.key] = `Min value is ${field.min}.`; continue; }
      if (n > field.max)    { errs[field.key] = `Max value is ${field.max}.`; }
    }
    setInputErrors(errs);
    return Object.keys(errs).length === 0;
  };

  /* ── Handle analyze click ───────────────────────────────────── */
  const handleAnalyze = async () => {
    if (!validate()) return;
    const npk = Object.fromEntries(
      SOIL_FIELDS.map((f) => [
        f.key,
        soilValues[f.key].trim() !== "" ? Number(soilValues[f.key]) : null,
      ])
    );
    await onAnalyze(npk);
    setShowResults(true);
  };

  /* ── Helpers ────────────────────────────────────────────────── */
  const hasAnyInput =
    Object.values(soilValues).some((v) => v.trim() !== "") ||
    (detections && detections.length > 0);

  return (
    <div className="flex flex-col gap-4 h-full">

      {/* ── NPK Input Card ────────────────────────────────────── */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-sm tracking-wide uppercase text-primary">
            <Sprout className="size-4" aria-hidden="true" />
            Soil Parameters
          </CardTitle>
        </CardHeader>
        <CardContent className="flex flex-col gap-3">
          {SOIL_FIELDS.map((field) => (
            <div key={field.key} className="flex flex-col gap-1">
              <label
                htmlFor={`soil-${field.key}`}
                className={cn("flex items-center gap-1.5 text-xs font-medium", field.color)}
              >
                {field.icon}
                {field.label}
                {field.unit && (
                  <span className="text-muted-foreground font-normal">({field.unit})</span>
                )}
              </label>
              <input
                id={`soil-${field.key}`}
                type="number"
                min={field.min}
                max={field.max}
                step={field.step}
                placeholder={field.placeholder}
                value={soilValues[field.key]}
                onChange={(e) => {
                  setSoilValues((prev) => ({ ...prev, [field.key]: e.target.value }));
                  setInputErrors((prev) => ({ ...prev, [field.key]: "" }));
                }}
                className={cn(
                  "w-full rounded-md border bg-background px-3 py-1.5 text-sm",
                  "placeholder:text-muted-foreground/50 focus:outline-none focus:ring-1 focus:ring-primary",
                  inputErrors[field.key] ? "border-destructive" : "border-input",
                )}
                aria-invalid={!!inputErrors[field.key]}
                aria-describedby={inputErrors[field.key] ? `err-${field.key}` : undefined}
              />
              {inputErrors[field.key] && (
                <p id={`err-${field.key}`} className="text-[0.7rem] text-destructive flex items-center gap-1">
                  <AlertTriangle className="size-3" aria-hidden="true" />
                  {inputErrors[field.key]}
                </p>
              )}

              {/* Live classification badge from result */}
              {soilValues[field.key].trim() !== "" && !inputErrors[field.key] && analysisResult?.npk_summary && (() => {
                const status = analysisResult.npk_summary[field.key as keyof typeof analysisResult.npk_summary];
                if (!status || typeof status !== "object" || !("level" in status)) return null;
                return (
                  <Badge variant="outline" className={cn("w-fit text-[0.65rem]", LEVEL_BADGE[(status as { level: NutrientLevel }).level])}>
                    {(status as { level: NutrientLevel }).level}
                  </Badge>
                );
              })()}
            </div>
          ))}

          <Separator className="my-1" />

          {/* Source indicators */}
          <div className="flex flex-wrap gap-1.5 text-[0.65rem] text-muted-foreground">
            {Object.values(soilValues).some((v) => v.trim() !== "") && (
              <span className="flex items-center gap-1">
                <span className="inline-block size-1.5 rounded-full bg-green-400" />
                NPK values entered
              </span>
            )}
            {detections && detections.length > 0 && (
              <span className="flex items-center gap-1">
                <span className="inline-block size-1.5 rounded-full bg-blue-400" />
                {detections.length} detection{detections.length > 1 ? "s" : ""} ready
              </span>
            )}
          </div>

          <Button
            onClick={handleAnalyze}
            disabled={isAnalyzing || !hasAnyInput}
            className="w-full gap-1.5"
            size="sm"
          >
            {isAnalyzing ? (
              <Loader2 className="size-3.5 animate-spin" aria-hidden="true" />
            ) : (
              <Sparkles className="size-3.5" aria-hidden="true" />
            )}
            {isAnalyzing ? "Analysing…" : "AI Analyse"}
          </Button>

          {!hasAnyInput && (
            <p className="text-[0.7rem] text-muted-foreground text-center">
              Enter NPK values or capture/upload an image first.
            </p>
          )}

          {analysisError && (
            <div role="alert" className="flex items-start gap-1.5 rounded-md border border-destructive/50 bg-destructive/10 px-2.5 py-2 text-[0.7rem] text-destructive">
              <AlertTriangle className="size-3 mt-0.5 shrink-0" aria-hidden="true" />
              {analysisError}
            </div>
          )}
        </CardContent>
      </Card>

      {/* ── AI Analysis Results Card ──────────────────────────── */}
      {analysisResult && (
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle className="flex items-center gap-2 text-sm tracking-wide uppercase text-primary">
                <Sparkles className="size-4" aria-hidden="true" />
                {analysisResult.is_fallback ? "Rule-Based Analysis" : "AI Analysis"}
              </CardTitle>
              <div className="flex items-center gap-1.5">
                {analysisResult.sources_used.map((s) => (
                  <Badge key={s} variant="outline" className="text-[0.6rem] border-primary/30 text-primary/70">
                    {s === "npk" ? "Soil" : "Image"}
                  </Badge>
                ))}
                <button
                  onClick={() => setShowResults((v) => !v)}
                  className="text-muted-foreground hover:text-foreground transition-colors"
                  aria-label={showResults ? "Collapse results" : "Expand results"}
                >
                  {showResults ? <ChevronUp className="size-4" /> : <ChevronDown className="size-4" />}
                </button>
              </div>
            </div>
          </CardHeader>

          {showResults && (
            <CardContent className="flex flex-col gap-3 text-sm">
              {/* Fallback notice */}
              {analysisResult.is_fallback && (
                <div className="flex items-start gap-2 rounded-md border border-yellow-500/40 bg-yellow-500/10 px-2.5 py-2 text-[0.7rem] text-yellow-400">
                  <Info className="size-3.5 mt-0.5 shrink-0" aria-hidden="true" />
                  <span>AI unavailable (quota or network issue) — showing rule-based analysis from your entered values.</span>
                </div>
              )}

              {/* NPK classification badges */}
              {analysisResult.npk_summary && (
                <div className="flex flex-col gap-1.5">
                  {SOIL_FIELDS.map((field) => {
                    const status = analysisResult.npk_summary![field.key as keyof typeof analysisResult.npk_summary];
                    if (!status || typeof status !== "object" || !("level" in status)) return null;
                    const s = status as { level: NutrientLevel; value: number | null; note: string };
                    if (s.level === "Not provided") return null;
                    return (
                      <div key={field.key} className="flex items-center justify-between gap-2">
                        <span className={cn("flex items-center gap-1.5 text-xs", field.color)}>
                          {field.icon} {field.label}
                        </span>
                        <Badge variant="outline" className={cn("text-[0.65rem]", LEVEL_BADGE[s.level])}>
                          {s.level}
                        </Badge>
                      </div>
                    );
                  })}
                  <Separator className="my-1" />
                </div>
              )}

              <AnalysisSection title="🌱 Soil Health" content={analysisResult.soil_health} />
              <Separator />
              <AnalysisSection title="🔬 Plant Health" content={analysisResult.plant_health} />
              <Separator />
              <AnalysisSection title="✅ Recommendations" content={analysisResult.recommendations} />
            </CardContent>
          )}
        </Card>
      )}
    </div>
  );
}

// ── Sub-component ─────────────────────────────────────────────────────────────

function AnalysisSection({ title, content }: { title: string; content: string }) {
  return (
    <div className="flex flex-col gap-1">
      <p className="text-xs font-semibold text-primary/80">{title}</p>
      <p className="text-xs text-muted-foreground leading-relaxed whitespace-pre-wrap">
        {content}
      </p>
    </div>
  );
}

