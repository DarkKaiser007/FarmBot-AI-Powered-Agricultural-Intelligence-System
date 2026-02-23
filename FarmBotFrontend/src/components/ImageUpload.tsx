import { useCallback, useEffect, useRef, useState } from "react";
import { Upload, Camera, Loader2, ImageIcon, Radio, RefreshCw, WifiOff, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";
import { cn } from "@/lib/utils";
import { RPI_STREAM_URL, checkRpiStream, captureRpiFrame as fetchRpiCapture } from "@/lib/api";

interface ImageUploadProps {
  onFileSelected: (file: File) => void;
  annotatedImage: string | null; // base64 JPEG
  isLoading: boolean;
  onClear?: () => void;
}

export function ImageUpload({
  onFileSelected,
  annotatedImage,
  isLoading,
  onClear,
}: ImageUploadProps) {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const videoRef = useRef<HTMLVideoElement>(null);
  const [dragOver, setDragOver] = useState(false);
  const [cameraActive, setCameraActive] = useState(false);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<string>("upload");

  /* ── RPi Cam state ─────────────────────────────────────────── */
  const rpiImgRef = useRef<HTMLImageElement>(null);
  const [rpiConnected, setRpiConnected] = useState<boolean | null>(null);
  const [rpiFrozen, setRpiFrozen] = useState(false);
  const [rpiChecking, setRpiChecking] = useState(false);
  const [rpiCapturing, setRpiCapturing] = useState(false);

  /* ── File handling ─────────────────────────────────────────── */
  const handleFile = useCallback(
    (file: File) => {
      const url = URL.createObjectURL(file);
      setPreviewUrl(url);
      onFileSelected(file);
    },
    [onFileSelected],
  );

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragOver(false);
      const file = e.dataTransfer.files?.[0];
      if (file && file.type.startsWith("image/")) handleFile(file);
    },
    [handleFile],
  );

  const handleInputChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0];
      if (file) handleFile(file);
    },
    [handleFile],
  );

  /* ── Camera handling ───────────────────────────────────────── */
  const startCamera = useCallback(async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: "environment" },
      });
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
        setCameraActive(true);
      }
    } catch {
      // Camera not available — silently ignore
    }
  }, []);

  const stopCamera = useCallback(() => {
    const stream = videoRef.current?.srcObject as MediaStream | null;
    stream?.getTracks().forEach((t) => t.stop());
    if (videoRef.current) videoRef.current.srcObject = null;
    setCameraActive(false);
  }, []);

  const captureFrame = useCallback(() => {
    const video = videoRef.current;
    if (!video) return;
    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    canvas.getContext("2d")?.drawImage(video, 0, 0);
    canvas.toBlob(
      (blob) => {
        if (blob) {
          const file = new File([blob], "capture.jpg", { type: "image/jpeg" });
          handleFile(file);
          stopCamera();
        }
      },
      "image/jpeg",
      0.92,
    );
  }, [handleFile, stopCamera]);

  /* ── RPi Cam helpers ───────────────────────────────────────── */
  const checkRpiStatus = useCallback(async () => {
    setRpiChecking(true);
    try {
      const status = await checkRpiStream();
      setRpiConnected(status.connected);
    } catch {
      setRpiConnected(false);
    } finally {
      setRpiChecking(false);
    }
  }, []);

  // Check RPi stream status when tab is activated
  useEffect(() => {
    if (activeTab === "rpi") {
      setRpiFrozen(false);
      checkRpiStatus();
    }
  }, [activeTab, checkRpiStatus]);

  const captureRpiFrame = useCallback(async () => {
    setRpiCapturing(true);
    try {
      // Fetch a single high-quality JPEG from the backend
      const file = await fetchRpiCapture();
      setRpiFrozen(true);
      handleFile(file);
    } catch (err) {
      console.error("RPi capture failed:", err);
      setRpiConnected(false);
    } finally {
      setRpiCapturing(false);
    }
  }, [handleFile]);

  /* ── Display image (shared by both modes) ──────────────────── */
  const displaySrc = annotatedImage
    ? `data:image/jpeg;base64,${annotatedImage}`
    : previewUrl;

  /* Whether to show the camera viewfinder (only when camera tab
     is active AND the camera stream is live) */
  const showCameraViewfinder = activeTab === "camera" && cameraActive;
  const showRpiViewfinder = activeTab === "rpi" && !rpiFrozen;

  return (
    <div className="flex flex-col gap-4">
      {/* ── Input mode tabs ───────────────────────── */}
      <Tabs
        value={activeTab}
        className="w-full"
        onValueChange={(v: string) => {
          setActiveTab(v);
          if (v === "camera") startCamera();
          else stopCamera();
          if (v === "rpi") setRpiFrozen(false);
        }}
      >
        <TabsList className="w-full grid grid-cols-3 mb-3">
          <TabsTrigger value="upload" className="gap-1.5">
            <Upload className="size-3.5" aria-hidden="true" />
            Upload Photo
          </TabsTrigger>
          <TabsTrigger value="camera" className="gap-1.5">
            <Camera className="size-3.5" aria-hidden="true" />
            Live Camera
          </TabsTrigger>
          <TabsTrigger value="rpi" className="gap-1.5">
            <Radio className="size-3.5" aria-hidden="true" />
            RPi Cam
          </TabsTrigger>
        </TabsList>

        {/* ── Upload input area ─────────────────────── */}
        <TabsContent value="upload">
          <Card
            className={cn(
              "border-dashed border-2 cursor-pointer transition-colors hover:border-primary/60",
              dragOver && "border-primary bg-primary/5",
              "py-12",
            )}
            role="button"
            tabIndex={0}
            aria-label="Upload a plant image"
            onClick={() => fileInputRef.current?.click()}
            onKeyDown={(e: React.KeyboardEvent) => {
              if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                fileInputRef.current?.click();
              }
            }}
            onDragOver={(e: React.DragEvent) => {
              e.preventDefault();
              setDragOver(true);
            }}
            onDragLeave={() => setDragOver(false)}
            onDrop={handleDrop}
          >
            <CardContent className="flex flex-col items-center justify-center gap-3 p-0">
              <ImageIcon className="size-10 text-muted-foreground" aria-hidden="true" />
              <div className="text-center">
                <p className="text-sm font-medium">
                  Drop a plant image here or click to browse
                </p>
                <p className="text-xs text-muted-foreground mt-1">
                  JPEG, PNG, or WebP
                </p>
              </div>
            </CardContent>
          </Card>

          <input
            ref={fileInputRef}
            type="file"
            accept="image/jpeg,image/png,image/webp"
            className="hidden"
            onChange={handleInputChange}
            aria-label="Choose plant image file"
          />
        </TabsContent>

        {/* ── Camera viewfinder ─────────────────────── */}
        <TabsContent value="camera">
          <Card className="overflow-hidden">
            <CardContent className="p-0 relative">
              {/* eslint-disable-next-line jsx-a11y/media-has-caption */}
              <video
                ref={videoRef}
                className="w-full rounded-lg bg-black min-h-[280px]"
                playsInline
                muted
              />
              {cameraActive && (
                <Button
                  className="absolute bottom-4 left-1/2 -translate-x-1/2"
                  size="lg"
                  onClick={(e: React.MouseEvent) => {
                    e.stopPropagation();
                    captureFrame();
                  }}
                  aria-label="Capture photo"
                >
                  <Camera className="size-4 mr-1" aria-hidden="true" />
                  Capture
                </Button>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        {/* ── RPi Cam viewfinder ───────────────────── */}
        <TabsContent value="rpi">
          <Card className="overflow-hidden">
            <CardContent className="p-0 relative">
              {rpiConnected === false && (
                <div className="flex flex-col items-center justify-center gap-3 py-16 text-muted-foreground">
                  <WifiOff className="size-10 text-red-400" aria-hidden="true" />
                  <p className="text-sm font-medium text-red-400">
                    RPi stream unavailable
                  </p>
                  <p className="text-xs text-muted-foreground text-center max-w-[240px]">
                    Check that the Raspberry Pi camera is online and the RTSP server is running.
                  </p>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={checkRpiStatus}
                    disabled={rpiChecking}
                  >
                    {rpiChecking ? (
                      <Loader2 className="size-3.5 mr-1 animate-spin" aria-hidden="true" />
                    ) : (
                      <RefreshCw className="size-3.5 mr-1" aria-hidden="true" />
                    )}
                    Retry
                  </Button>
                </div>
              )}

              {rpiConnected !== false && (
                <>
                  {/* MJPEG stream image */}
                  {!rpiFrozen && (
                    <img
                      ref={rpiImgRef}
                      src={RPI_STREAM_URL}
                      alt="RPi camera live stream"
                      crossOrigin="anonymous"
                      className="w-full rounded-lg bg-black min-h-[280px] object-contain"
                      onError={() => setRpiConnected(false)}
                    />
                  )}

                  {/* Frozen frame preview (after capture, before result) */}
                  {rpiFrozen && previewUrl && (
                    <img
                      src={previewUrl}
                      alt="Captured RPi frame"
                      className="w-full rounded-lg bg-black min-h-[280px] object-contain"
                    />
                  )}

                  {/* Capture / Resume buttons */}
                  <div className="absolute bottom-4 left-1/2 -translate-x-1/2 flex gap-2">
                    {!rpiFrozen ? (
                      <Button
                        size="lg"
                        disabled={rpiCapturing}
                        onClick={(e: React.MouseEvent) => {
                          e.stopPropagation();
                          captureRpiFrame();
                        }}
                        aria-label="Capture RPi frame"
                      >
                        {rpiCapturing ? (
                          <Loader2 className="size-4 mr-1 animate-spin" aria-hidden="true" />
                        ) : (
                          <Camera className="size-4 mr-1" aria-hidden="true" />
                        )}
                        {rpiCapturing ? "Capturing…" : "Capture Frame"}
                      </Button>
                    ) : (
                      <Button
                        variant="outline"
                        size="lg"
                        onClick={(e: React.MouseEvent) => {
                          e.stopPropagation();
                          setRpiFrozen(false);
                        }}
                        aria-label="Resume RPi stream"
                      >
                        <Radio className="size-4 mr-1" aria-hidden="true" />
                        Resume Stream
                      </Button>
                    )}
                  </div>
                </>
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>

      {/* ── Shared result display (always visible) ─── */}
      {(displaySrc || isLoading) && !showCameraViewfinder && !showRpiViewfinder && (
        <Card className="overflow-hidden">
          <CardContent className="p-0 relative">
            {displaySrc && (
              <>
                <img
                  src={displaySrc}
                  alt={annotatedImage ? "Annotated detection result" : "Uploaded plant image"}
                  className="w-full rounded-lg object-contain max-h-[480px]"
                  width={640}
                  height={480}
                />
                {/* Clear button */}
                {!isLoading && onClear && (
                  <button
                    onClick={() => {
                      setPreviewUrl(null);
                      if (fileInputRef.current) fileInputRef.current.value = "";
                      setRpiFrozen(false);
                      onClear();
                    }}
                    className="absolute top-2 right-2 rounded-full bg-background/80 hover:bg-background border border-border p-1 transition-colors"
                    aria-label="Clear image"
                  >
                    <X className="size-4 text-muted-foreground" aria-hidden="true" />
                  </button>
                )}
              </>
            )}
            {isLoading && (
              <div className={cn(
                "flex items-center justify-center bg-background/60 rounded-lg backdrop-blur-sm",
                displaySrc ? "absolute inset-0" : "py-16",
              )}>
                <Loader2 className="size-8 animate-spin text-primary" />
                <span className="ml-2 text-sm font-medium">Analysing…</span>
              </div>
            )}
          </CardContent>
        </Card>
      )}
    </div>
  );
}
