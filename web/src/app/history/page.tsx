import { AnalyzedAppsHistory } from "@/components/AnalyzedAppsHistory";

export const metadata = {
  title: "Analysis history | PrivacyLens",
  description: "All apps previously analyzed by PrivacyLens.",
};

export default function HistoryPage() {
  return (
    <main className="mx-auto max-w-2xl flex-1 px-4 py-6 pb-24">
      <h1 className="text-3xl font-bold tracking-tight">Analysis history</h1>
      <p className="mt-2 text-zinc-600 dark:text-zinc-400">
        Every app PrivacyLens has analyzed, with the latest grade and option to
        re-run analysis for updated policies.
      </p>
      <div className="mt-10">
        <AnalyzedAppsHistory />
      </div>
    </main>
  );
}
