import { Leaf } from "lucide-react";
import { Badge } from "@/components/ui/badge";

interface HeaderProps {
  device: string | null;
  backendOnline: boolean;
}

export function Header({ device, backendOnline }: HeaderProps) {
  return (
    <header className="flex flex-col items-center gap-2 pt-8 pb-2">
      <div className="flex items-center gap-3">
        <Leaf className="size-9 text-primary" aria-hidden="true" />
        <h1
          className="text-4xl font-black tracking-[0.18em] uppercase bg-gradient-to-br from-green-400 via-emerald-300 to-green-600 bg-clip-text text-transparent select-none"
          style={{ textWrap: "balance" }}
        >
          FarmBot
        </h1>
      </div>

      <p className="text-xs tracking-[0.25em] uppercase text-muted-foreground">
        AI-Powered Plant &amp; Disease Detection
      </p>

      <div className="flex items-center gap-2 mt-1">
        <Badge
          variant="outline"
          className="text-[0.65rem] tracking-wider border-primary/40 text-primary"
        >
          {backendOnline ? (
            <>
              <span className="inline-block size-1.5 rounded-full bg-green-400 mr-1" aria-hidden="true" />
              Online
            </>
          ) : (
            <>
              <span className="inline-block size-1.5 rounded-full bg-red-400 mr-1" aria-hidden="true" />
              Offline
            </>
          )}
        </Badge>
        {device && (
          <Badge
            variant="outline"
            className="text-[0.65rem] tracking-wider border-primary/40 text-primary"
          >
            ⚡ {device === "mps" ? "Apple MPS" : device.toUpperCase()}
          </Badge>
        )}
      </div>
    </header>
  );
}
