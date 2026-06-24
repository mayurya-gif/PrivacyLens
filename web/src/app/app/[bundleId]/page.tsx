import { notFound } from "next/navigation";
import Link from "next/link";
import { ExternalLink } from "lucide-react";
import { GradeRing } from "@/components/GradeRing";
import { ScoreBreakdown } from "@/components/ScoreBreakdown";
import { ScoreMethodologySection } from "@/components/ScoreMethodologySection";
import { AnalyzeButton, ReanalyzeButton } from "@/components/AnalyzeActionButton";
import { AnalysisPending } from "@/components/AnalysisPending";
import { VerdictBanner } from "@/components/VerdictBanner";
import { CriticalAlertStrip } from "@/components/CriticalAlertStrip";
import { SignalTierView } from "@/components/SignalTierView";
import { ChangeTimelineView } from "@/components/ChangeTimelineView";
import { PeerComparisonView } from "@/components/PeerComparisonView";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ScoreHistoryChart } from "@/components/ScoreHistoryChart";
import {
  getAppSignals,
  getPeerComparison,
  getPolicyChanges,
  getScoreHistory,
} from "@/lib/api";
import { resolveAppProfile } from "@/lib/resolve-app-profile";
import { displayVerdict } from "@/lib/utils";

interface PageProps {
  params: Promise<{ bundleId: string }>;
}

export async function generateMetadata({ params }: PageProps) {
  const { bundleId } = await params;
  const decodedId = decodeURIComponent(bundleId);
  const profile = await resolveAppProfile(decodedId);
  if (!profile) {
    return { title: "App not found | PrivacyLens" };
  }
  const grade = profile.riskScore?.overallGrade ?? "?";
  return {
    title: `${profile.appName} — Grade ${grade} | PrivacyLens`,
    description: displayVerdict(profile.riskScore) || `Privacy grade ${grade}`,
  };
}

export default async function AppDetailPage({ params }: PageProps) {
  const { bundleId } = await params;
  const decodedId = decodeURIComponent(bundleId);

  const profile = await resolveAppProfile(decodedId);
  if (!profile) {
    notFound();
  }

  const score = profile.riskScore;
  const isAnalyzing =
    !score &&
    (profile.analysisStatus === "pending" ||
      profile.analysisStatus === "started" ||
      profile.analysisStatus === "processing" ||
      profile.analysisStatus === "queued");

  const needsBackend =
    profile.analysisStatus === "not_started" && !score;

  let scoreHistory: Awaited<ReturnType<typeof getScoreHistory>> = [];
  let signalGroup: Awaited<ReturnType<typeof getAppSignals>> | null = null;
  let policyChanges: Awaited<ReturnType<typeof getPolicyChanges>> = [];
  let peerComparison: Awaited<ReturnType<typeof getPeerComparison>> = null;

  if (score) {
    try {
      scoreHistory = await getScoreHistory(decodedId);
    } catch {
      // History is optional
    }
    try {
      [signalGroup, policyChanges, peerComparison] = await Promise.all([
        getAppSignals(decodedId),
        getPolicyChanges(decodedId),
        getPeerComparison(decodedId),
      ]);
    } catch {
      // PrivacyLens endpoints optional when backend is partially available
    }
  }

  const verdict = displayVerdict(score);
  const hasSignals =
    signalGroup &&
    signalGroup.critical.length +
      signalGroup.high.length +
      signalGroup.medium.length +
      signalGroup.info.length >
      0;

  return (
    <main className="mx-auto max-w-2xl px-4 py-12">
      <section className="mb-12 flex flex-col items-center gap-8 sm:flex-row sm:items-start">
        {profile.iconUrl && (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={profile.iconUrl}
            alt={profile.appName}
            className="h-24 w-24 shrink-0 rounded-2xl shadow-md"
          />
        )}
        <div className="flex-1 text-center sm:text-left">
          <h1 className="text-3xl font-bold tracking-tight">{profile.appName}</h1>
          <p className="text-zinc-500">{profile.developerName}</p>
          {profile.category && (
            <Badge variant="secondary" className="mt-2">
              {profile.category}
            </Badge>
          )}
          <div className="mt-4 flex flex-wrap items-center justify-center gap-3 sm:justify-start">
            {profile.appStoreUrl && (
              <a
                href={profile.appStoreUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 text-sm text-zinc-500 hover:text-zinc-900 dark:hover:text-zinc-50"
              >
                App Store <ExternalLink className="h-3 w-3" />
              </a>
            )}
            {!score && !isAnalyzing && <AnalyzeButton bundleId={decodedId} />}
            {score && !isAnalyzing && <ReanalyzeButton bundleId={decodedId} />}
          </div>
        </div>
        {score && <GradeRing score={score} size={120} className="sm:ml-auto" />}
      </section>

      {isAnalyzing ? (
        <AnalysisPending bundleId={decodedId} initialProfile={profile} />
      ) : score ? (
        <>
          {verdict && <VerdictBanner verdict={verdict} grade={score.overallGrade} />}

          {signalGroup && signalGroup.critical.length > 0 && (
            <CriticalAlertStrip signals={signalGroup.critical} />
          )}

          <ScoreBreakdown profile={profile} />
          <ScoreMethodologySection profile={profile} />

          <div className="space-y-8">
            <ScoreHistoryChart history={scoreHistory} />
            {hasSignals && signalGroup && <SignalTierView group={signalGroup} />}
            {peerComparison && <PeerComparisonView peer={peerComparison} />}
            <ChangeTimelineView changes={policyChanges} />

            {profile.dataTypes.length > 0 && (
              <Card>
                <CardHeader>
                  <CardTitle>Data types collected</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="flex flex-wrap gap-2">
                    {profile.dataTypes.map((dt) => (
                      <Badge key={dt.name} variant="secondary">
                        {dt.name}
                        {dt.linked && " (linked)"}
                      </Badge>
                    ))}
                  </div>
                </CardContent>
              </Card>
            )}
          </div>
        </>
      ) : (
        <div className="rounded-2xl bg-zinc-50 p-8 text-center dark:bg-zinc-900/50">
          <p className="text-zinc-600 dark:text-zinc-400">
            {needsBackend
              ? "App Store metadata loaded. Start the PrivacyLens backend to run a full privacy analysis."
              : "This app hasn't been analyzed yet."}
          </p>
          <div className="mt-4">
            <AnalyzeButton bundleId={decodedId} />
          </div>
        </div>
      )}

      <p className="mt-12 text-center text-xs text-zinc-500">
        Based on publicly declared information. Actual data practices may differ.
      </p>

      <div className="mt-6 text-center">
        <Link
          href={`/compare?a=${encodeURIComponent(decodedId)}`}
          className="text-sm text-zinc-500 hover:text-zinc-900 dark:hover:text-zinc-50"
        >
          Compare with another app →
        </Link>
      </div>
    </main>
  );
}
