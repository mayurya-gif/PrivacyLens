import { ToolsPanel } from "@/components/ToolsPanel";

export const metadata = {
  title: "Tools | PrivacyLens",
  description: "Data broker removal and GDPR/CCPA privacy rights letters.",
};

export default function ToolsPage() {
  return (
    <main className="mx-auto max-w-2xl flex-1 px-4 py-6 pb-24">
      <ToolsPanel />
    </main>
  );
}
