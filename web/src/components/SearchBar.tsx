"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Search, Loader2 } from "lucide-react";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { analyzeApp, getAppProfile, searchApps } from "@/lib/api";
import {
  ANALYSIS_POLL_INTERVAL_MS,
  ANALYSIS_POLL_MAX_ATTEMPTS,
  isAnalysisComplete,
  isAnalysisFailed,
  waitForAnalysisPoll,
} from "@/lib/polling";
import type { SearchResult } from "@/lib/types";

interface SearchBarProps {
  placeholder?: string;
  autoNavigate?: boolean;
  onSelect?: (result: SearchResult) => void;
  className?: string;
}

export function SearchBar({
  placeholder = "Search any App Store app…",
  autoNavigate = true,
  onSelect,
  className,
}: SearchBarProps) {
  const router = useRouter();
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<SearchResult[]>([]);
  const [loading, setLoading] = useState(false);
  const [open, setOpen] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSearch(value: string) {
    setQuery(value);
    if (value.length < 2) {
      setResults([]);
      setOpen(false);
      setError(null);
      return;
    }

    setLoading(true);
    setError(null);
    try {
      const data = await searchApps(value);
      setResults(data);
      setOpen(data.length > 0);
    } catch (err) {
      setResults([]);
      setOpen(false);
      setError(err instanceof Error ? err.message : "Search failed.");
    } finally {
      setLoading(false);
    }
  }

  function handleSelect(result: SearchResult) {
    setOpen(false);
    setQuery(result.appName);
    setError(null);
    if (onSelect) {
      onSelect(result);
    } else if (autoNavigate) {
      router.push(`/app/${encodeURIComponent(result.bundleId)}`);
    }
  }

  return (
    <div className={`relative ${className ?? ""}`}>
      <div className="relative">
        <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-zinc-400" />
        <Input
          value={query}
          onChange={(e) => handleSearch(e.target.value)}
          placeholder={placeholder}
          className="pl-10 pr-10"
          onFocus={() => results.length > 0 && setOpen(true)}
        />
        {loading && (
          <Loader2 className="absolute right-3 top-1/2 h-4 w-4 -translate-y-1/2 animate-spin text-zinc-400" />
        )}
      </div>

      {error && (
        <p className="mt-2 text-left text-xs text-red-500" role="alert">
          {error}
        </p>
      )}

      {open && results.length > 0 && (
        <div className="absolute z-50 mt-2 w-full overflow-hidden rounded-2xl border border-zinc-200 bg-white shadow-lg dark:border-zinc-800 dark:bg-zinc-900">
          {results.map((result) => (
            <button
              key={result.bundleId}
              type="button"
              onClick={() => handleSelect(result)}
              className="flex w-full items-center gap-3 px-4 py-3 text-left hover:bg-zinc-50 dark:hover:bg-zinc-800/50"
            >
              {result.iconUrl && (
                // eslint-disable-next-line @next/next/no-img-element
                <img
                  src={result.iconUrl}
                  alt=""
                  className="h-10 w-10 rounded-xl"
                />
              )}
              <div>
                <p className="font-medium">{result.appName}</p>
                <p className="text-xs text-zinc-500">{result.developerName}</p>
              </div>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

export function AnalyzeButton({ bundleId }: { bundleId: string }) {
  const router = useRouter();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleAnalyze() {
    setLoading(true);
    setError(null);
    try {
      const profile = await analyzeApp(bundleId);

      if (isAnalysisComplete(profile)) {
        router.refresh();
        return;
      }

      for (let i = 0; i < ANALYSIS_POLL_MAX_ATTEMPTS; i++) {
        await waitForAnalysisPoll(ANALYSIS_POLL_INTERVAL_MS);
        const latest = await getAppProfile(bundleId);
        if (isAnalysisComplete(latest)) {
          router.refresh();
          return;
        }
        if (isAnalysisFailed(latest.analysisStatus)) {
          setError("Analysis failed.");
          return;
        }
      }
      setError("Analysis is taking longer than expected. Please refresh.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Analysis failed.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="inline-flex flex-col items-center gap-2">
      <Button onClick={handleAnalyze} disabled={loading} variant="outline">
        {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : "Analyze now"}
      </Button>
      {error && (
        <p className="text-xs text-red-500" role="alert">
          {error}
        </p>
      )}
    </div>
  );
}
