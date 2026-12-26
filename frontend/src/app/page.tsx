"use client";

import { useState } from "react";
import { AgentActivityFeed } from "@/components/AgentActivityFeed";
import { runAnalysisStream, type StreamEvent } from "@/lib/streamAnalysis";

export default function HomePage() {
  const [events, setEvents] = useState<StreamEvent[]>([]);
  const [analysisId, setAnalysisId] = useState<string | null>(null);
  const [readinessScore, setReadinessScore] = useState<number | null>(null);
  const [isRunning, setIsRunning] = useState(false);

  async function handleSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const formData = new FormData(e.currentTarget);
    setEvents([]);
    setAnalysisId(null);
    setReadinessScore(null);
    setIsRunning(true);

    try {
      await runAnalysisStream(formData, (evt) => {
        setEvents((prev) => [...prev, evt]);
        if (evt.analysis_id) setAnalysisId(evt.analysis_id);
        if (evt.type === "result" && evt.data && typeof evt.data.readiness_score === "number") {
          setReadinessScore(evt.data.readiness_score);
        }
      });
    } catch (err) {
      setEvents((prev) => [
        ...prev,
        { type: "error", message: err instanceof Error ? err.message : "Request failed." },
      ]);
    } finally {
      setIsRunning(false);
    }
  }

  return (
    <main className="mx-auto grid max-w-5xl gap-8 px-6 py-10 md:grid-cols-2">
      <form onSubmit={handleSubmit} className="space-y-4 rounded-xl border border-slate-200 bg-white p-6 shadow-xs">
        <h1 className="text-2xl font-bold text-slate-900">employeed.ai</h1>
        <p className="text-sm text-slate-600">Upload your resume and target job description to build your prep plan.</p>
        <input name="full_name" required placeholder="Full Name" className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
        <input name="target_role" required placeholder="Target Role (e.g., Backend Engineer)" className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
        <input name="company_name" placeholder="Company Name" className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
        <input name="skills" placeholder="Skills (comma-separated)" className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
        <input name="education" placeholder="Education" className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
        <input name="resume" type="file" accept=".pdf,.docx" required className="w-full text-sm text-slate-700" />
        <textarea name="job_description" required rows={5} placeholder="Paste the full Job Description..." className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
        <button disabled={isRunning} className="w-full rounded-lg bg-blue-700 py-2.5 text-sm font-medium text-white hover:bg-blue-800 disabled:opacity-50">
          {isRunning ? "Preparing Career Plan..." : "Generate Preparation Plan"}
        </button>
      </form>

      <AgentActivityFeed events={events} analysisId={analysisId} readinessScore={readinessScore} isRunning={isRunning} />
    </main>
  );
}
