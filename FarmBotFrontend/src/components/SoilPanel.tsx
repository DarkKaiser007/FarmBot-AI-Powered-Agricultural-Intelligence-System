import { Droplets, Thermometer, FlaskConical, Sprout } from "lucide-react";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";

const soilMetrics: { label: string; value: string; icon: React.ReactNode }[] = [
  { label: "Nitrogen (N)", value: "—", icon: <FlaskConical className="size-3.5 text-green-500" aria-hidden="true" /> },
  { label: "Phosphorus (P)", value: "—", icon: <FlaskConical className="size-3.5 text-blue-400" aria-hidden="true" /> },
  { label: "Potassium (K)", value: "—", icon: <FlaskConical className="size-3.5 text-purple-400" aria-hidden="true" /> },
  { label: "Soil pH", value: "—", icon: <Droplets className="size-3.5 text-yellow-400" aria-hidden="true" /> },
  { label: "Moisture", value: "—", icon: <Droplets className="size-3.5 text-cyan-400" aria-hidden="true" /> },
  { label: "Temperature", value: "—", icon: <Thermometer className="size-3.5 text-orange-400" aria-hidden="true" /> },
];

export function SoilPanel() {
  return (
    <div className="flex flex-col gap-4 h-full">
      {/* ── NPK Card ──────────────────────────────── */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-sm tracking-wide uppercase text-primary">
            <Sprout className="size-4" aria-hidden="true" />
            Soil &amp; Nutrient Levels
          </CardTitle>
        </CardHeader>
        <CardContent className="flex flex-col gap-0">
          {soilMetrics.map((m, i) => (
            <div key={m.label}>
              {i > 0 && <Separator className="my-0" />}
              <div className="flex items-center justify-between py-2.5 text-sm">
                <span className="flex items-center gap-2 font-medium text-muted-foreground">
                  {m.icon}
                  {m.label}
                </span>
                <span className="text-foreground/50 italic tabular-nums">
                  {m.value}
                </span>
              </div>
            </div>
          ))}
        </CardContent>
      </Card>

      {/* ── Recommendations Card ──────────────────── */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-sm tracking-wide uppercase text-primary">
            <Sprout className="size-4" aria-hidden="true" />
            Recommendations
          </CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-muted-foreground italic leading-relaxed">
            Connect soil sensors to enable real-time NPK analysis and
            AI-generated treatment recommendations.
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
