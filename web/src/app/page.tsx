import Link from "next/link";
import { Shield, Search, BarChart3, FileText } from "lucide-react";
import { SearchBar } from "@/components/SearchBar";
import { Button } from "@/components/ui/button";

export default function HomePage() {
  return (
    <main className="flex-1">
      {/* Hero */}
      <section className="mx-auto max-w-5xl px-4 py-20 text-center">
        <div className="mb-6 inline-flex items-center gap-2 rounded-full bg-[#34C759]/10 px-4 py-1.5 text-sm font-medium text-[#34C759]">
          <Shield className="h-4 w-4" />
          Privacy intelligence for iOS apps
        </div>

        <h1 className="mx-auto max-w-3xl text-4xl font-bold tracking-tight sm:text-5xl lg:text-6xl">
          Is this app{" "}
          <span className="text-[#FF3B30]">spying</span> on you?
        </h1>

        <p className="mx-auto mt-6 max-w-2xl text-lg text-zinc-600 dark:text-zinc-400">
          PrivacyLens aggregates App Store nutrition labels, privacy policies, and
          known tracker databases to give you a clear, actionable privacy grade — in
          plain language, not legalese.
        </p>

        <div className="mx-auto mt-10 max-w-xl">
          <SearchBar />
        </div>

        <p className="mt-4 text-xs text-zinc-500">
          Based on publicly declared information. Actual data practices may differ.
        </p>
      </section>

      {/* Features */}
      <section className="border-t border-zinc-200/60 bg-white dark:border-zinc-800 dark:bg-zinc-950">
        <div className="mx-auto grid max-w-5xl gap-8 px-4 py-16 sm:grid-cols-3">
          <FeatureCard
            icon={<Search className="h-6 w-6 text-[#FF375F]" />}
            title="Data collection"
            description="See exactly what personal data an app claims to collect — location, contacts, health, and more."
          />
          <FeatureCard
            icon={<BarChart3 className="h-6 w-6 text-[#FF9F0A]" />}
            title="Third-party sharing"
            description="Cross-reference declared SDKs against Exodus and DuckDuckGo tracker databases."
          />
          <FeatureCard
            icon={<FileText className="h-6 w-6 text-[#30D158]" />}
            title="Policy consistency"
            description="Detect when a privacy policy contradicts what the App Store label claims."
          />
        </div>
      </section>

      {/* CTA */}
      <section className="mx-auto max-w-5xl px-4 py-16 text-center">
        <h2 className="text-2xl font-bold">Compare two apps side by side</h2>
        <p className="mt-2 text-zinc-600 dark:text-zinc-400">
          Choosing between messaging apps? Compare their privacy grades head-to-head.
        </p>
        <Button asChild className="mt-6" size="lg">
          <Link href="/compare">Open comparison tool</Link>
        </Button>
      </section>
    </main>
  );
}

function FeatureCard({
  icon,
  title,
  description,
}: {
  icon: React.ReactNode;
  title: string;
  description: string;
}) {
  return (
    <div className="rounded-2xl bg-zinc-50 p-6 dark:bg-zinc-900/50">
      <div className="mb-4">{icon}</div>
      <h3 className="font-semibold">{title}</h3>
      <p className="mt-2 text-sm text-zinc-600 dark:text-zinc-400">{description}</p>
    </div>
  );
}
