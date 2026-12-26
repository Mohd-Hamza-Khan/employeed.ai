"use client";

import type { StreamEvent } from "@/lib/streamAnalysis";
import { handbookDownloadUrl } from "@/lib/streamAnalysis";

interface Props {
  events: StreamEvent[];
  analysisId: string | null;
  readinessScore: number | null;
  isRunning: boolean;
}

export function AgentActivityFeed({ events, analysisId, readinessScore, isRunning }: Props) {
  return (
    <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
      <div className="mb-4 flex items-center justify-between">
        <h2 className="text-lg font-semibold text-slate-900">Agent Activity</h2>
        {isRunning && (
          <span className="rounded-full bg-blue-50 px-3 py-1 text-xs font-medium text-blue-700">
            Running workflow...
          </span>
        )}
      </div>

      <ol className="space-y-2.5 text-sm text-slate-700">
        {events.map((evt, idx) => (
          <li key={idx} className="flex items-start gap-2 rounded-lg bg-slate-50 px-3 py-2">
            <span className="mt-1 h-2 w-2 shrink-0 rounded-full bg-blue-600" />
            <div>
              {evt.node && <span className="mr-1.5 font-mono text-xs text-blue-700">[{evt.node}]</span>}
              <span>{evt.message ?? evt.type}</span>
            </div>
          </li>
        ))}
      </ol>

      {analysisId && readinessScore !== null && !isRunning && (
        <div className="mt-5 flex flex-wrap items-center justify-between gap-4 border-t border-slate-100 pt-4">
          <div>
            <p className="text-xs uppercase tracking-wide text-slate-500">Interview Readiness</p>
            <p className="text-2xl font-bold text-slate-900">{readinessScore}/100</p>
          </div>
          <a
            href={handbookDownloadUrl(analysisId)}
            className="rounded-lg bg-blue-700 px-4 py-2 text-sm font-medium text-white hover:bg-blue-800"
          >
            Download PDF Handbook
          </a>
        </div>
      )}
    </section>
  );
}
