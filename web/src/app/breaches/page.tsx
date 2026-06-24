import { BreachMonitorPanel } from "@/components/BreachMonitorPanel";

export const metadata = {
  title: "Breach monitor | PrivacyLens",
  description: "Check if your email addresses appear in known data breaches.",
};

export default function BreachesPage() {
  return (
    <main className="mx-auto max-w-2xl flex-1 px-4 py-6 pb-24">
      <BreachMonitorPanel />
    </main>
  );
}
