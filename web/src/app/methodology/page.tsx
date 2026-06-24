// web/src/app/methodology/page.tsx
// Public methodology centre — linked from every grade in the iOS app
// Phase 23E — PrivacyLens

import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "How we score apps — PrivacyLens methodology",
  description:
    "A complete explanation of how PrivacyLens calculates privacy grades, " +
    "which signals we detect, and how the override system works.",
};

const SCORING_DIMS = [
  {
    id: "collection",
    label: "Arc 1 — Data Collection Breadth",
    weight: "40% of overall grade",
    description:
      "We read the App Store privacy nutrition label that Apple requires " +
      "every developer to complete. We count how many sensitive data types " +
      "the app declares collecting, and weight more sensitive types more heavily.",
    sources: ["Apple iTunes Search API", "App Store nutrition label"],
    examples: [
      "Precise location linked to identity: high penalty",
      "Health data shared with third parties: high penalty",
      "Usage data not linked to identity: low penalty",
    ],
  },
  {
    id: "sharing",
    label: "Arc 2 — Third-Party Sharing",
    weight: "40% of overall grade",
    description:
      "We cross-reference the app's declared software components against " +
      "public databases of known advertising and tracking tools maintained " +
      "by privacy research organisations. We also read the privacy policy " +
      "for named third-party recipients.",
    sources: [
      "Exodus Privacy tracker database",
      "DuckDuckGo Tracker Radar",
      "App Store Privacy Manifest",
      "Privacy policy NLP analysis",
    ],
    examples: [
      "Meta Audience Network SDK detected: high penalty",
      "Google Analytics SDK detected: medium penalty",
      "Crash reporting SDK (Sentry): informational only",
    ],
  },
  {
    id: "clarity",
    label: "Arc 3 — Policy Clarity",
    weight: "20% of overall grade",
    description:
      "We analyse the privacy policy using a vagueness scoring engine " +
      "grounded in academic research (Reidenberg et al. 2016; Bhatia et al. 2016). " +
      "Policies that use vague hedging language score lower. Policies that " +
      "name specific companies, retention periods, and legal bases score higher.",
    sources: ["Published privacy policy (web-fetched)", "Vagueness taxonomy research"],
    examples: [
      '"We may share certain data with various partners": high vagueness penalty',
      '"We share your email with Mailchimp for receipts, deleted after 12 months": specificity bonus',
      '"We value your privacy": reassurance penalty (no concrete commitment)',
    ],
  },
];

const OVERRIDE_RULES = [
  {
    level: "Hard floor — Grade F",
    color: "text-red-600",
    signals: [
      "data_sold — explicit data sale disclosed in privacy policy",
      "fingerprinting_sdk — device fingerprinting SDK detected",
      "children_data — children's data collected without COPPA mechanism",
      "label_policy_mismatch — App Store label contradicts privacy policy",
      "third_party_ads_minors — behavioural ads served to potential minors",
    ],
    explanation:
      "Any one of these signals forces the grade to F regardless of arc scores. " +
      "These represent active deception or legal risk, not just poor practice.",
  },
  {
    level: "Soft floor — Grade D",
    color: "text-orange-600",
    signals: [
      "no_deletion_mechanism — no GDPR/CCPA deletion right available",
      "coppa_risk — COPPA compliance concern",
      "indefinite_retention — data kept indefinitely",
      "unsafe_international_transfer — data transferred abroad without safeguards",
    ],
    explanation:
      "Any one of these signals prevents a grade better than D. " +
      "The computed arc score is used only if it is already D or F.",
  },
  {
    level: "Warning cap — Grade C",
    color: "text-amber-600",
    signals: ["Three or more HIGH-tier signals fired simultaneously"],
    explanation:
      "An app with many serious (but not critical) signals cannot score A or B.",
  },
];

export default function MethodologyPage() {
  return (
    <main className="max-w-3xl mx-auto px-4 py-12 pb-24">
      <div className="mb-8">
        <p className="text-sm text-zinc-500 mb-2">
          PrivacyLens · Scoring methodology · Model v2.0
        </p>
        <h1 className="text-3xl font-semibold tracking-tight mb-3">
          How we score apps
        </h1>
        <p className="text-zinc-600 leading-relaxed">
          Every PrivacyLens grade is produced by analysing publicly available
          information that app developers have already disclosed to Apple and
          to their users. We do not access app code, intercept network traffic,
          or install anything on your device. This page explains every component
          of our scoring in full.
        </p>
      </div>

      <div className="bg-green-50 border border-green-200 rounded-xl p-5 mb-8">
        <h2 className="text-sm font-semibold text-green-800 mb-1">
          Independence
        </h2>
        <p className="text-sm text-green-700 leading-relaxed">
          PrivacyLens earns revenue from user subscriptions and B2B API
          contracts. We accept no payment from any app developer we grade.
          Any app with a commercial relationship with PrivacyLens is excluded
          from grading entirely.
        </p>
      </div>

      <section className="mb-10">
        <h2 className="text-xl font-semibold mb-4">Our three data sources</h2>
        <div className="space-y-3">
          {[
            {
              num: "1",
              title: "Apple App Store privacy nutrition label",
              desc:
                "Accessed via Apple's public iTunes Search API. " +
                "Developers are required by Apple to complete this accurately. " +
                "We do not modify or interpret this data — we display it as declared.",
            },
            {
              num: "2",
              title: "Published privacy policy",
              desc:
                "Fetched from the URL the developer provided to Apple. " +
                "We run automated language analysis on this publicly available " +
                "document. We do not republish the policy — we analyse it.",
            },
            {
              num: "3",
              title: "Public tracker and SDK databases",
              desc:
                "We cross-reference declared software components against " +
                "Exodus Privacy and DuckDuckGo Tracker Radar — publicly " +
                "maintained databases of known tracking and advertising tools. " +
                "We note presence as declared, not what these tools do in any specific app.",
            },
          ].map((s) => (
            <div key={s.num} className="flex gap-4 p-4 border border-zinc-200 rounded-lg">
              <span className="text-zinc-400 font-mono text-sm font-medium w-6 shrink-0">
                {s.num}
              </span>
              <div>
                <p className="text-sm font-medium mb-1">{s.title}</p>
                <p className="text-sm text-zinc-500 leading-relaxed">{s.desc}</p>
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="mb-10">
        <h2 className="text-xl font-semibold mb-4">Scoring dimensions</h2>
        <p className="text-sm text-zinc-500 mb-5">
          The overall grade is a weighted combination of three arc scores,
          each ranging from 0 (worst) to 100 (best).
        </p>
        <div className="space-y-5">
          {SCORING_DIMS.map((dim) => (
            <div key={dim.id} className="border border-zinc-200 rounded-xl overflow-hidden">
              <div className="bg-zinc-50 px-5 py-3 flex justify-between items-center">
                <h3 className="text-sm font-semibold">{dim.label}</h3>
                <span className="text-xs text-zinc-500 font-medium">{dim.weight}</span>
              </div>
              <div className="px-5 py-4 space-y-3">
                <p className="text-sm text-zinc-600 leading-relaxed">{dim.description}</p>
                <div>
                  <p className="text-xs font-medium text-zinc-400 uppercase tracking-wide mb-2">
                    Sources
                  </p>
                  <ul className="space-y-1">
                    {dim.sources.map((s) => (
                      <li key={s} className="text-xs text-zinc-500 flex gap-2">
                        <span className="text-zinc-300">·</span>
                        {s}
                      </li>
                    ))}
                  </ul>
                </div>
                <div>
                  <p className="text-xs font-medium text-zinc-400 uppercase tracking-wide mb-2">
                    Examples
                  </p>
                  <ul className="space-y-1">
                    {dim.examples.map((e) => (
                      <li key={e} className="text-xs text-zinc-500 font-mono bg-zinc-50 px-2 py-1 rounded">
                        {e}
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="mb-10">
        <h2 className="text-xl font-semibold mb-2">Grade override rules</h2>
        <p className="text-sm text-zinc-500 mb-5">
          Override rules can only lower a grade, never raise it.
          They apply when specific high-severity signals are detected,
          regardless of the arc score calculation.
        </p>
        <div className="space-y-4">
          {OVERRIDE_RULES.map((rule) => (
            <div key={rule.level} className="border border-zinc-200 rounded-xl overflow-hidden">
              <div className="bg-zinc-50 px-5 py-3">
                <h3 className={`text-sm font-semibold ${rule.color}`}>{rule.level}</h3>
              </div>
              <div className="px-5 py-4">
                <p className="text-sm text-zinc-600 mb-3">{rule.explanation}</p>
                <ul className="space-y-1">
                  {rule.signals.map((s) => (
                    <li key={s} className="text-xs font-mono text-zinc-500 bg-zinc-50 px-2 py-1 rounded">
                      {s}
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="mb-10">
        <h2 className="text-xl font-semibold mb-3">Limitations</h2>
        <div className="bg-amber-50 border border-amber-200 rounded-xl p-5">
          <ul className="space-y-3 text-sm text-amber-800 leading-relaxed">
            <li>
              <strong>We score declared intent, not verified behaviour.</strong>{" "}
              An app that makes false declarations to Apple may score better than
              its actual practices warrant.
            </li>
            <li>
              <strong>We are not conducting a legal or security audit.</strong>{" "}
              Our assessments are independent analysis of public documents.
              &ldquo;May raise COPPA concerns&rdquo; means our system detected a pattern —
              not that a court has ruled the app violated COPPA.
            </li>
            <li>
              <strong>Data has a freshness limit.</strong>{" "}
              We re-score apps approximately every 90 days. Policies updated
              after our last fetch will not be reflected until the next refresh.
            </li>
          </ul>
        </div>
      </section>

      <section className="mb-10" id="changelog">
        <h2 className="text-xl font-semibold mb-4">Model version history</h2>
        <div className="space-y-4">
          <div className="border border-zinc-200 rounded-xl p-5" id="v2-0">
            <div className="flex justify-between items-start mb-2">
              <h3 className="text-sm font-semibold">Model v2.0</h3>
              <span className="text-xs text-zinc-400">June 2026</span>
            </div>
            <ul className="text-sm text-zinc-500 space-y-1 leading-relaxed">
              <li>· Added vagueness scoring engine (Reidenberg/Bhatia taxonomy)</li>
              <li>· Arc 3 now measures policy clarity instead of self-reported consistency</li>
              <li>· Added grade override layer for 9 critical/serious signals</li>
              <li>· Added label-vs-policy consistency checker</li>
              <li>· All existing apps re-scored; previous grades archived</li>
            </ul>
          </div>
          <div className="border border-zinc-200 rounded-xl p-5">
            <div className="flex justify-between items-start mb-2">
              <h3 className="text-sm font-semibold">Model v1.0</h3>
              <span className="text-xs text-zinc-400">Initial release</span>
            </div>
            <ul className="text-sm text-zinc-500 space-y-1 leading-relaxed">
              <li>· Three-arc scoring: collection, sharing, consistency (self-reported)</li>
              <li>· 20-signal threat taxonomy</li>
              <li>· Basic label-vs-policy comparison</li>
            </ul>
          </div>
        </div>
      </section>

      <section>
        <h2 className="text-xl font-semibold mb-3">Dispute a grade</h2>
        <p className="text-sm text-zinc-600 leading-relaxed mb-4">
          If you are an app developer and believe a grade is based on
          factually incorrect data — a misread policy URL, an outdated
          nutrition label, or a false positive — you can submit a
          correction request. We review all requests within 14 business days.
        </p>
        <a
          href="/dispute"
          className="inline-block bg-zinc-900 text-white text-sm font-medium
                     px-5 py-2.5 rounded-lg hover:bg-zinc-700 transition-colors"
        >
          Submit a correction request →
        </a>
      </section>
    </main>
  );
}
