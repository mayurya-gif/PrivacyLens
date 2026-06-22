import { AlertsPanel } from "@/components/AlertsPanel";

export const metadata = {
  title: "Alerts | PrivacyLens",
  description: "Privacy grade change alerts for your watchlist.",
};

export default function AlertsPage() {
  return (
    <main className="mx-auto max-w-2xl flex-1 px-4 py-6 pb-24">
      <AlertsPanel />
    </main>
  );
}
