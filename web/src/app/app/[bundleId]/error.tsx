"use client";

import Link from "next/link";
import { Button } from "@/components/ui/button";

export default function AppDetailError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <main className="mx-auto flex max-w-lg flex-col items-center px-4 py-24 text-center">
      <h1 className="text-2xl font-bold">Something went wrong</h1>
      <p className="mt-4 text-sm text-zinc-600 dark:text-zinc-400">
        {error.message || "We couldn't load this app's privacy profile."}
      </p>
      <div className="mt-8 flex gap-3">
        <Button onClick={reset} variant="outline">
          Try again
        </Button>
        <Button asChild>
          <Link href="/">Search apps</Link>
        </Button>
      </div>
    </main>
  );
}
