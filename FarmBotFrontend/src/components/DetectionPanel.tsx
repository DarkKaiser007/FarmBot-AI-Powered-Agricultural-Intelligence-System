import { ScanSearch, AlertTriangle } from "lucide-react";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { Separator } from "@/components/ui/separator";
import type { Detection } from "@/lib/types";

interface DetectionPanelProps {
  detections: Detection[] | null;
  isLoading: boolean;
}

export function DetectionPanel({ detections, isLoading }: DetectionPanelProps) {
  return (
    <Card className="h-full">
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-sm tracking-wide uppercase text-primary">
          <ScanSearch className="size-4" aria-hidden="true" />
          Detection Results
        </CardTitle>
      </CardHeader>

      <CardContent className="flex flex-col gap-3">
        {/* Loading state */}
        {isLoading && (
          <div className="flex flex-col items-center gap-2 py-6 text-muted-foreground animate-pulse">
            <ScanSearch className="size-8" aria-hidden="true" />
            <p className="text-sm">Scanning…</p>
          </div>
        )}

        {/* Idle — nothing submitted yet */}
        {!isLoading && detections === null && (
          <p className="text-sm text-muted-foreground py-4 text-center">
            Upload a photo or use camera to detect plants &amp;&nbsp;diseases.
          </p>
        )}

        {/* No detections found */}
        {!isLoading && detections !== null && detections.length === 0 && (
          <div className="flex flex-col items-center gap-2 py-4 text-amber-400">
            <AlertTriangle className="size-6" aria-hidden="true" />
            <p className="text-sm font-medium">No Detections Found</p>
            <p className="text-xs text-muted-foreground text-center">
              Try a clearer or closer image.
            </p>
          </div>
        )}

        {/* Detection list */}
        {!isLoading &&
          detections &&
          detections.length > 0 &&
          detections.map((det, i) => (
            <div key={`${det.label}-${i}`}>
              {i > 0 && <Separator className="my-1" />}
              <DetectionItem detection={det} />
            </div>
          ))}

        {/* Summary count */}
        {!isLoading && detections && detections.length > 0 && (
          <p
            className="text-[0.7rem] text-muted-foreground text-right mt-1 tabular-nums"
            aria-live="polite"
          >
            {detections.length} detection{detections.length > 1 ? "s" : ""}
          </p>
        )}
      </CardContent>
    </Card>
  );
}

/* ── Single detection row ─────────────────────────────────────── */

function DetectionItem({ detection }: { detection: Detection }) {
  const confPct = Math.round(detection.confidence * 100);

  return (
    <div className="group rounded-md border-l-[3px] border-primary bg-primary/5 px-3 py-2.5 transition-colors hover:bg-primary/10">
      <div className="flex items-start justify-between gap-2 min-w-0">
        <div className="min-w-0">
          <p className="text-sm font-semibold truncate text-foreground">
            {detection.plant}
          </p>
          <p className="text-xs text-primary/80 truncate">
            {detection.condition !== "N/A" ? detection.condition : "—"}
          </p>
        </div>
        <span className="text-xs font-semibold text-muted-foreground whitespace-nowrap tabular-nums">
          {confPct}%
        </span>
      </div>

      <Progress
        value={confPct}
        className="mt-2 h-1.5"
        aria-label={`Confidence: ${confPct}%`}
      />
    </div>
  );
}
