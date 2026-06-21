"use client";

import { useEffect, useRef } from "react";
import { X } from "lucide-react";
import type { KpiInsight } from "@/lib/kpi-insights";

interface KpiInfoModalProps {
  insight: KpiInsight | null;
  onClose: () => void;
}

export function KpiInfoModal({ insight, onClose }: KpiInfoModalProps) {
  const dialogRef = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;

    if (insight) {
      if (!dialog.open) dialog.showModal();
    } else if (dialog.open) {
      dialog.close();
    }
  }, [insight]);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;

    function handleClose() {
      onClose();
    }

    dialog.addEventListener("close", handleClose);
    return () => dialog.removeEventListener("close", handleClose);
  }, [onClose]);

  if (!insight) return null;

  return (
    <dialog
      ref={dialogRef}
      className="fixed inset-0 z-50 m-auto w-[min(100%-2rem,28rem)] max-h-[85vh] overflow-hidden rounded-2xl border border-zinc-200 bg-white p-0 shadow-xl backdrop:bg-black/40 open:flex open:flex-col dark:border-zinc-800 dark:bg-zinc-950"
      onClick={(e) => {
        if (e.target === dialogRef.current) dialogRef.current?.close();
      }}
    >
      <div className="flex items-start justify-between gap-4 border-b border-zinc-100 px-5 py-4 dark:border-zinc-800">
        <div>
          <h2 className="text-lg font-semibold">{insight.title}</h2>
          <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-400">{insight.summary}</p>
        </div>
        <button
          type="button"
          onClick={() => dialogRef.current?.close()}
          className="rounded-lg p-1 text-zinc-500 hover:bg-zinc-100 hover:text-zinc-900 dark:hover:bg-zinc-800 dark:hover:text-zinc-50"
          aria-label="Close"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <div className="overflow-y-auto px-5 py-4">
        <ul className="mb-5 space-y-2">
          {insight.bullets.map((bullet) => (
            <li
              key={bullet}
              className="flex gap-2 text-sm text-zinc-600 dark:text-zinc-400"
            >
              <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-zinc-400" />
              {bullet}
            </li>
          ))}
        </ul>

        <div className="space-y-3 rounded-xl bg-zinc-50 p-4 dark:bg-zinc-900/50">
          <p className="text-xs font-medium uppercase tracking-wide text-zinc-500">
            For this app
          </p>
          {insight.details.map(({ label, value }) => (
            <div key={label} className="flex flex-col gap-0.5 sm:flex-row sm:justify-between sm:gap-4">
              <span className="text-sm text-zinc-500">{label}</span>
              <span className="text-sm font-medium sm:text-right">{value}</span>
            </div>
          ))}
        </div>
      </div>
    </dialog>
  );
}
