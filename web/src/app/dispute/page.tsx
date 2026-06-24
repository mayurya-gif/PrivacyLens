"use client";

import { useState } from "react";

type FormState = {
  bundle_id: string;
  developer_email: string;
  disputed_signal_key: string;
  dispute_description: string;
  evidence_url: string;
};

export default function DisputePage() {
  const [form, setForm] = useState<FormState>({
    bundle_id: "",
    developer_email: "",
    disputed_signal_key: "",
    dispute_description: "",
    evidence_url: "",
  });
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<{
    request_id: number;
    message: string;
    sla_deadline: string;
  } | null>(null);
  const [error, setError] = useState<string | null>(null);

  const update =
    (key: keyof FormState) =>
    (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) =>
      setForm((f) => ({ ...f, [key]: e.target.value }));

  const submit = async () => {
    if (!form.bundle_id || !form.developer_email || !form.dispute_description) {
      setError("Please complete all required fields.");
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      const resp = await fetch("/api/corrections/submit", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(form),
      });
      if (!resp.ok) {
        const data = await resp.json();
        throw new Error(data.detail || "Submission failed");
      }
      setResult(await resp.json());
    } catch (e: unknown) {
      const message = e instanceof Error ? e.message : "Submission failed. Please try again.";
      setError(message);
    } finally {
      setSubmitting(false);
    }
  };

  if (result) {
    return (
      <main className="max-w-xl mx-auto px-4 py-16 pb-24 text-center">
        <div className="text-4xl mb-4">✓</div>
        <h1 className="text-2xl font-semibold mb-2">Request received</h1>
        <p className="text-zinc-500 mb-4">{result.message}</p>
        <p className="text-sm text-zinc-400">
          SLA deadline: {new Date(result.sla_deadline).toLocaleDateString()}
        </p>
        <a href="/methodology" className="text-sm text-blue-600 mt-6 inline-block">
          Read our methodology →
        </a>
      </main>
    );
  }

  return (
    <main className="max-w-xl mx-auto px-4 py-12 pb-24">
      <h1 className="text-2xl font-semibold mb-2">Request a correction</h1>
      <p className="text-zinc-500 text-sm mb-6 leading-relaxed">
        If you believe a grade is based on factually incorrect data, submit a
        correction request. We review all requests within 14 business days.
        This process corrects data errors — it is not a mechanism to dispute
        our methodology or assessment conclusions.
      </p>

      <div className="space-y-4">
        <div>
          <label className="block text-sm font-medium mb-1">
            App bundle ID <span className="text-red-500">*</span>
          </label>
          <input
            type="text"
            placeholder="com.example.myapp"
            value={form.bundle_id}
            onChange={update("bundle_id")}
            className="w-full text-sm px-3 py-2 border border-zinc-300 rounded-lg
                       focus:outline-none focus:ring-2 focus:ring-zinc-400"
          />
        </div>

        <div>
          <label className="block text-sm font-medium mb-1">
            Developer email <span className="text-red-500">*</span>
          </label>
          <input
            type="email"
            placeholder="you@example.com"
            value={form.developer_email}
            onChange={update("developer_email")}
            className="w-full text-sm px-3 py-2 border border-zinc-300 rounded-lg
                       focus:outline-none focus:ring-2 focus:ring-zinc-400"
          />
        </div>

        <div>
          <label className="block text-sm font-medium mb-1">
            Which signal do you dispute?
          </label>
          <input
            type="text"
            placeholder="e.g. label_policy_mismatch (optional)"
            value={form.disputed_signal_key}
            onChange={update("disputed_signal_key")}
            className="w-full text-sm px-3 py-2 border border-zinc-300 rounded-lg
                       focus:outline-none focus:ring-2 focus:ring-zinc-400"
          />
          <p className="text-xs text-zinc-400 mt-1">
            See the <a href="/signals" className="text-blue-500">signal dictionary</a> for signal keys.
          </p>
        </div>

        <div>
          <label className="block text-sm font-medium mb-1">
            Describe the specific data error <span className="text-red-500">*</span>
          </label>
          <textarea
            rows={4}
            placeholder="Describe exactly what data point you believe is incorrect and why."
            value={form.dispute_description}
            onChange={update("dispute_description")}
            className="w-full text-sm px-3 py-2 border border-zinc-300 rounded-lg
                       resize-y focus:outline-none focus:ring-2 focus:ring-zinc-400"
          />
        </div>

        <div>
          <label className="block text-sm font-medium mb-1">Evidence URL</label>
          <input
            type="url"
            placeholder="https://… (link to updated policy or label)"
            value={form.evidence_url}
            onChange={update("evidence_url")}
            className="w-full text-sm px-3 py-2 border border-zinc-300 rounded-lg
                       focus:outline-none focus:ring-2 focus:ring-zinc-400"
          />
        </div>

        {error && <p className="text-sm text-red-600">{error}</p>}

        <button
          onClick={submit}
          disabled={submitting}
          className="w-full bg-zinc-900 text-white text-sm font-medium py-2.5
                     rounded-lg hover:bg-zinc-700 disabled:opacity-40 transition-colors"
        >
          {submitting ? "Submitting…" : "Submit correction request"}
        </button>

        <p className="text-xs text-zinc-400 text-center leading-relaxed">
          By submitting, you confirm you are an authorised representative
          of the app developer. False submissions may result in your
          app being excluded from future correction requests.
        </p>
      </div>
    </main>
  );
}
