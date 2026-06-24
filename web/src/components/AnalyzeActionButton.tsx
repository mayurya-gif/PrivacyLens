"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Loader2, RefreshCw } from "lucide-react";
import type { ComponentProps } from "react";
import { Button } from "@/components/ui/button";
import { runAnalysisFlow } from "@/lib/analyze-flow";

interface AnalyzeActionButtonProps {
  bundleId: string;
  reanalyze?: boolean;
  label?: string;
  variant?: ComponentProps<typeof Button>["variant"];
  size?: ComponentProps<typeof Button>["size"];
  className?: string;
  onComplete?: () => void;
}

export function AnalyzeActionButton({
  bundleId,
  reanalyze = false,
  label,
  variant = "outline",
  size = "default",
  className,
  onComplete,
}: AnalyzeActionButtonProps) {
  const router = useRouter();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const buttonLabel = label ?? (reanalyze ? "Re-analyze" : "Analyze now");

  async function handleClick() {
    setLoading(true);
    setError(null);
    try {
      await runAnalysisFlow(bundleId, { reanalyze });
      onComplete?.();
      router.refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Analysis failed.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className={`inline-flex flex-col items-start gap-2 ${className ?? ""}`}>
      <Button onClick={handleClick} disabled={loading} variant={variant} size={size}>
        {loading ? (
          <Loader2 className="h-4 w-4 animate-spin" />
        ) : reanalyze ? (
          <RefreshCw className="mr-1.5 h-4 w-4" />
        ) : null}
        {loading ? "Analyzing…" : buttonLabel}
      </Button>
      {error && (
        <p className="text-xs text-red-500" role="alert">
          {error}
        </p>
      )}
    </div>
  );
}

export function AnalyzeButton({ bundleId }: { bundleId: string }) {
  return <AnalyzeActionButton bundleId={bundleId} />;
}

export function ReanalyzeButton({
  bundleId,
  className,
}: {
  bundleId: string;
  className?: string;
}) {
  return (
    <AnalyzeActionButton
      bundleId={bundleId}
      reanalyze
      variant="outline"
      size="sm"
      className={className}
    />
  );
}
