"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Search, Loader2 } from "lucide-react";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { getClientApiUrl } from "@/lib/api";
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

  async function handleSearch(value: string) {
    setQuery(value);
    if (value.length < 2) {
      setResults([]);
      setOpen(false);
      return;
    }

    setLoading(true);
    try {
      const res = await fetch(
        `${getClientApiUrl()}/search?q=${encodeURIComponent(value)}`
      );
      if (res.ok) {
        const data = (await res.json()) as SearchResult[];
        setResults(data);
        setOpen(data.length > 0);
      }
    } finally {
      setLoading(false);
    }
  }

  function handleSelect(result: SearchResult) {
    setOpen(false);
    setQuery(result.appName);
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

  async function handleAnalyze() {
    setLoading(true);
    try {
      const res = await fetch(`${getClientApiUrl()}/apps/analyze`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ bundleId }),
      });
      if (!res.ok) return;

      const profile = await res.json();
      if (profile.analysisStatus === "complete") {
        router.refresh();
        return;
      }

      for (let i = 0; i < 30; i++) {
        await new Promise((r) => setTimeout(r, 2000));
        const statusRes = await fetch(
          `${getClientApiUrl()}/apps/${encodeURIComponent(bundleId)}/status`
        );
        if (!statusRes.ok) continue;
        const status = await statusRes.json();
        if (status.status === "finished" || status.status === "complete") {
          router.refresh();
          return;
        }
        if (status.status === "failed") return;
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <Button onClick={handleAnalyze} disabled={loading} variant="outline">
      {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : "Analyze now"}
    </Button>
  );
}
