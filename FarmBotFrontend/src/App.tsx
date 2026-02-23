import { useCallback, useEffect, useState } from "react";
import { Header } from "@/components/Header";
import { ImageUpload } from "@/components/ImageUpload";
import { DetectionPanel } from "@/components/DetectionPanel";
import { SoilPanel } from "@/components/SoilPanel";
import { AnalysisDashboard } from "@/components/AnalysisDashboard";
import { Footer } from "@/components/Footer";
import { detectPlant, checkHealth, analyzeWithGemini } from "@/lib/api";
import type { AnalysisResponse, Detection, NpkInput } from "@/lib/types";
import { TooltipProvider } from "@/components/ui/tooltip";
import { Loader2, Sparkles } from "lucide-react";

function App() {
  /* ── State ─────────────────────────────────────────────────── */
  const [detections, setDetections] = useState<Detection[] | null>(null);
  const [annotatedImage, setAnnotatedImage] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [device, setDevice] = useState<string | null>(null);
  const [backendOnline, setBackendOnline] = useState(false);

  /* ── Analysis state ───────────────────────────────────────── */
  const [analysisResult, setAnalysisResult] = useState<AnalysisResponse | null>(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysisError, setAnalysisError] = useState<string | null>(null);

  /* ── Health check on mount ─────────────────────────────────── */
  useEffect(() => {
    checkHealth()
      .then((h) => {
        setBackendOnline(true);
        setDevice(h.device);
      })
      .catch(() => setBackendOnline(false));
  }, []);

  /* ── Gemini analysis handler ───────────────────────────────── */
  const handleAnalyze = useCallback(async (npk: NpkInput) => {
    setIsAnalyzing(true);
    setAnalysisError(null);
    try {
      const result = await analyzeWithGemini({
        npk,
        detections: detections?.map((d) => ({ plant: d.plant, condition: d.condition, confidence: d.confidence })) ?? undefined,
      });
      setAnalysisResult(result);
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Analysis failed";
      setAnalysisError(msg);
    } finally {
      setIsAnalyzing(false);
    }
  }, [detections]);

  /* ── Clear handler ─────────────────────────────────────────── */
  const handleClear = useCallback(() => {
    setDetections(null);
    setAnnotatedImage(null);
    setError(null);
    setAnalysisResult(null);
    setAnalysisError(null);
  }, []);

  /* ── Inference handler ─────────────────────────────────────── */
  const handleFileSelected = useCallback(async (file: File) => {
    setIsLoading(true);
    setError(null);
    setDetections(null);
    setAnnotatedImage(null);

    try {
      const res = await detectPlant(file, true);
      setDetections(res.detections);
      setAnnotatedImage(res.annotated_image ?? null);
      setDevice(res.device);
      setBackendOnline(true);
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Unknown error";
      setError(msg);
      setDetections([]);
    } finally {
      setIsLoading(false);
    }
  }, []);

  return (
    <TooltipProvider>
      <div className="min-h-screen bg-background text-foreground flex flex-col">
        {/* Skip link for keyboard users */}
        <a
          href="#main-content"
          className="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:top-4 focus:left-4 bg-primary text-primary-foreground px-4 py-2 rounded-md"
        >
          Skip to Main Content
        </a>

        <Header device={device} backendOnline={backendOnline} />

        {/* ── Main three-column layout ────────────────────────── */}
        <main
          id="main-content"
          className="flex-1 w-full max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6"
        >
          {/* Error banner */}
          {error && (
            <div
              role="alert"
              className="mb-4 rounded-lg border border-destructive/50 bg-destructive/10 px-4 py-3 text-sm text-destructive"
            >
              {error}
            </div>
          )}

          <div className="grid grid-cols-1 lg:grid-cols-[280px_1fr_280px] gap-6">
            {/* Left — detection results */}
            <aside className="order-2 lg:order-1">
              <DetectionPanel detections={detections} isLoading={isLoading} />
            </aside>

            {/* Centre — image upload / result */}
            <section className="order-1 lg:order-2">
              <ImageUpload
                onFileSelected={handleFileSelected}
                annotatedImage={annotatedImage}
                isLoading={isLoading}
                onClear={handleClear}
              />
            </section>

            {/* Right — soil / NPK */}
            <aside className="order-3">
              <SoilPanel
                detections={detections}
                onAnalyze={handleAnalyze}
                isAnalyzing={isAnalyzing}
                analysisResult={analysisResult}
                analysisError={analysisError}
              />
            </aside>
          </div>

          {/* ── Analysis dashboard (centre, below grid) ─────── */}
          {(isAnalyzing || analysisResult) && (
            <div className="mt-6 border-t border-border pt-6">
              {isAnalyzing && !analysisResult && (
                <div className="flex flex-col items-center justify-center gap-3 py-12 text-muted-foreground">
                  <Loader2 className="size-8 animate-spin text-primary" aria-hidden="true" />
                  <p className="text-sm font-medium flex items-center gap-2">
                    <Sparkles className="size-4 text-primary" />
                    Running analysis…
                  </p>
                </div>
              )}
              {analysisResult && (
                <AnalysisDashboard
                  analysisResult={analysisResult}
                  detections={detections}
                />
              )}
            </div>
          )}
        </main>

        <Footer />
      </div>
    </TooltipProvider>
  );
}

export default App;
