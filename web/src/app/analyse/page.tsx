"use client";

import { useState } from "react";

type AnalysisResult = {
  overall_score: number;
  grade: string;
  grade_letter: string;
  modality_density: number;
  condition_density: number;
  generalization_density: number;
  quantifier_density: number;
  reassurance_count: number;
  specificity_score: number;
  flesch_kincaid_grade: number;
  word_count: number;
  sentence_count: number;
  flagged_sentences: Array<{
    text: string;
    score: number;
    is_high_stakes: boolean;
    explanation?: string;
  }>;
};

const SAMPLE = `We may share certain information with various third parties 
as appropriate to provide our services and for other business purposes 
from time to time. We generally use industry-standard security measures 
to protect your data. We value your privacy and are committed to 
protecting it using commercially reasonable means.`;

const GRADE_COLORS: Record<string, string> = {
  A: "text-green-600",
  B: "text-emerald-600",
  C: "text-amber-600",
  D: "text-orange-600",
  F: "text-red-600",
};

export default function AnalysePage() {
  const [text, setText] = useState(SAMPLE);
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const analyse = async () => {
    if (!text.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const resp = await fetch("/api/analyse-policy", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ policy_text: text }),
      });
      if (!resp.ok) throw new Error("Analysis failed");
      setResult(await resp.json());
    } catch {
      setError("Analysis failed. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="max-w-3xl mx-auto px-4 py-12 pb-24">
      <h1 className="text-3xl font-semibold tracking-tight mb-2">
        Privacy policy analyser
      </h1>
      <p className="text-zinc-500 text-sm mb-6">
        Paste any privacy policy text to see how PrivacyLens&apos;s vagueness
        scorer would assess it. This is the same engine used to calculate
        the Policy Clarity arc in every app grade.
      </p>

      <textarea
        className="w-full h-40 text-sm font-mono p-3 border border-zinc-300
                   rounded-lg resize-y focus:outline-none focus:ring-2 focus:ring-zinc-400 mb-3"
        value={text}
        onChange={(e) => setText(e.target.value)}
        placeholder="Paste privacy policy text here…"
      />

      <div className="flex gap-3 mb-6">
        <button
          onClick={analyse}
          disabled={loading || !text.trim()}
          className="bg-zinc-900 text-white text-sm font-medium px-5 py-2.5
                     rounded-lg hover:bg-zinc-700 disabled:opacity-40
                     transition-colors"
        >
          {loading ? "Analysing…" : "Analyse"}
        </button>
        <button
          onClick={() => {
            setText(SAMPLE);
            setResult(null);
          }}
          className="text-sm text-zinc-500 hover:text-zinc-800 transition-colors"
        >
          Load example
        </button>
      </div>

      {error && <p className="text-sm text-red-600 mb-4">{error}</p>}

      {result && (
        <div className="space-y-5">
          <div className="border border-zinc-200 rounded-xl p-5">
            <div className="flex items-start gap-6">
              <div className="text-center">
                <div className={`text-5xl font-bold ${GRADE_COLORS[result.grade_letter]}`}>
                  {result.grade_letter}
                </div>
                <div className="text-xs text-zinc-400 mt-1">grade</div>
              </div>
              <div>
                <div className="text-2xl font-semibold mb-1">
                  {result.overall_score}/100
                </div>
                <div className="text-sm text-zinc-500">
                  {result.word_count} words · {result.sentence_count} sentences ·
                  Reading grade {result.flesch_kincaid_grade.toFixed(1)}
                </div>
              </div>
            </div>
          </div>

          <div className="border border-zinc-200 rounded-xl p-5">
            <h2 className="text-sm font-semibold mb-3">Vagueness signals detected</h2>
            <div className="space-y-2 text-sm">
              {[
                ["Hedging verbs (may, might, could…)", result.modality_density, "per 100 words"],
                ["Condition phrases (as appropriate…)", result.condition_density, "per 100 words"],
                ["Generalisations (typically, often…)", result.generalization_density, "per 100 words"],
                ["Reassurance phrases", result.reassurance_count, "occurrences"],
                ["Specificity signals (bonus)", result.specificity_score, "/100"],
              ].map(([label, val, unit]) => (
                <div key={String(label)} className="flex items-center gap-3">
                  <span className="text-zinc-500 w-52">{label}</span>
                  <span className="font-mono text-zinc-800">
                    {typeof val === "number" ? val.toFixed(1) : val} {unit}
                  </span>
                </div>
              ))}
            </div>
          </div>

          {result.flagged_sentences.length > 0 && (
            <div className="border border-zinc-200 rounded-xl overflow-hidden">
              <div className="bg-zinc-50 px-5 py-3">
                <h2 className="text-sm font-semibold">Most vague sentences</h2>
              </div>
              <div className="divide-y divide-zinc-100">
                {result.flagged_sentences.map((s, i) => (
                  <div key={i} className="px-5 py-4">
                    <div className="flex items-center gap-2 mb-1">
                      <span className="text-xs font-mono font-medium text-red-600">
                        Score: {s.score}/100
                      </span>
                      {s.is_high_stakes && (
                        <span className="text-xs px-2 py-0.5 bg-red-50 text-red-600 rounded-full">
                          About data sharing
                        </span>
                      )}
                    </div>
                    {s.explanation && (
                      <p className="text-sm font-medium text-zinc-700 mb-1">
                        {s.explanation}
                      </p>
                    )}
                    <p className="text-xs text-zinc-400 font-mono leading-relaxed">
                      &ldquo;{s.text}&rdquo;
                    </p>
                  </div>
                ))}
              </div>
            </div>
          )}

          <p className="text-xs text-zinc-400 text-center">
            This analysis is for demonstration purposes. Grades in the app
            combine this vagueness score with data collection and SDK signals.
          </p>
        </div>
      )}
    </main>
  );
}
