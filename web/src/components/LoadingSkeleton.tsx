export function AppDetailSkeleton() {
  return (
    <main className="mx-auto max-w-2xl px-4 py-12 animate-pulse">
      <section className="mb-12 flex flex-col items-center gap-8 sm:flex-row sm:items-start">
        <div className="h-24 w-24 rounded-2xl bg-zinc-200 dark:bg-zinc-800" />
        <div className="flex-1 space-y-3">
          <div className="h-8 w-48 rounded-lg bg-zinc-200 dark:bg-zinc-800" />
          <div className="h-4 w-32 rounded bg-zinc-200 dark:bg-zinc-800" />
          <div className="h-6 w-20 rounded-full bg-zinc-200 dark:bg-zinc-800" />
        </div>
        <div className="h-[120px] w-[120px] rounded-full bg-zinc-200 dark:bg-zinc-800" />
      </section>
      <div className="mb-12 grid grid-cols-1 gap-4 sm:grid-cols-3">
        {[1, 2, 3].map((i) => (
          <div key={i} className="h-24 rounded-2xl bg-zinc-200 dark:bg-zinc-800" />
        ))}
      </div>
      <div className="space-y-4">
        <div className="h-40 rounded-2xl bg-zinc-200 dark:bg-zinc-800" />
        <div className="h-56 rounded-2xl bg-zinc-200 dark:bg-zinc-800" />
      </div>
    </main>
  );
}

export function SearchResultsSkeleton() {
  return (
    <div className="space-y-3 animate-pulse">
      {[1, 2, 3].map((i) => (
        <div key={i} className="flex items-center gap-3 rounded-xl p-3">
          <div className="h-10 w-10 rounded-xl bg-zinc-200 dark:bg-zinc-800" />
          <div className="space-y-2">
            <div className="h-4 w-36 rounded bg-zinc-200 dark:bg-zinc-800" />
            <div className="h-3 w-24 rounded bg-zinc-200 dark:bg-zinc-800" />
          </div>
        </div>
      ))}
    </div>
  );
}
