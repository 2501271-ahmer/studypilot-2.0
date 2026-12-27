"use client";

import { useEffect, useState } from "react";
import { Download, Info, ShieldCheck } from "lucide-react";
import { getToken } from "@/lib/api";
import { StudyPilotService } from "@/lib/services";

function getDownloadBaseUrl(): string {
  const isVercel = typeof window !== "undefined" && window.location.hostname.endsWith(".vercel.app");
  const envUrl = (process.env.NEXT_PUBLIC_API_URL || "").trim().replace(/\/+$/, "");
  if (envUrl && !(isVercel && (envUrl.includes("localhost") || envUrl.includes("127.0.0.1")))) {
    return envUrl;
  }
  return isVercel ? "https://studypilot-20-api.vercel.app" : "http://127.0.0.1:8000";
}

export function SupportQueuePanel() {
  const [data, setData] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    StudyPilotService.supportQueue()
      .then((res) => {
        if (active) setData(res);
      })
      .catch((err) => {
        if (active) setError(err?.message || "Could not load support queue");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  if (loading) {
    return <div className="sp-card p-5 text-sm opacity-70">Loading advisory support queue…</div>;
  }
  if (error) {
    return <div className="sp-card border border-rose-500/30 p-5 text-sm text-rose-500">{error}</div>;
  }
  if (!data) return null;

  return (
    <div className="sp-card p-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-sm font-bold">Educator Advisory Support Queue</h3>
          <p className="mt-0.5 text-xs opacity-70">{data.note}</p>
        </div>
        <span className="rounded-full bg-slate-500/10 px-3 py-1 text-xs font-semibold">
          {data.queue.length} ranked · {data.insufficient_data_count} insufficient data
        </span>
      </div>
      {data.queue.length === 0 ? (
        <p className="mt-3 text-xs opacity-65">No students currently have enough recorded data to rank.</p>
      ) : (
        <div className="mt-3 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200/70 opacity-70 dark:border-slate-700/70">
                <th className="py-2 pr-3">Rank</th>
                <th className="py-2 pr-3">Student</th>
                <th className="py-2 pr-3">Level</th>
                <th className="py-2 pr-3">Score</th>
                <th className="py-2 pr-3">Top Factor</th>
                <th className="py-2">Coverage</th>
              </tr>
            </thead>
            <tbody>
              {data.queue.map((row: any) => (
                <tr key={row.student.id} className="border-b border-slate-200/40 dark:border-slate-700/40">
                  <td className="py-2 pr-3 font-bold">#{row.queue_rank}</td>
                  <td className="py-2 pr-3">{row.student.name} (@{row.student.username})</td>
                  <td className="py-2 pr-3 capitalize">{row.support_level.replace(/_/g, " ")}</td>
                  <td className="py-2 pr-3 font-semibold">{row.support_indicator_score}/100</td>
                  <td className="py-2 pr-3">{row.top_factor || "—"}</td>
                  <td className="py-2">{row.data_coverage_pct}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

export function IntelligencePanel() {
  const [report, setReport] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    StudyPilotService.myIntelligence()
      .then((data) => {
        if (active) setReport(data);
      })
      .catch((err) => {
        if (active) setError(err?.message || "Could not load academic intelligence");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  async function downloadReport(fmt: "csv" | "json") {
    try {
      const res = await fetch(`${getDownloadBaseUrl()}/api/v1/student-intelligence/me/report.${fmt}`, {
        headers: { Authorization: `Bearer ${getToken()}` },
      });
      if (!res.ok) throw new Error("Download failed");
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `studypilot_report.${fmt}`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err: any) {
      setError(err?.message || "Could not download report");
    }
  }

  if (loading) {
    return <div className="sp-card p-5 text-sm opacity-70">Loading your academic summary…</div>;
  }
  if (error) {
    return <div className="sp-card border border-rose-500/30 p-5 text-sm text-rose-500">{error}</div>;
  }
  if (!report) return null;

  const mf = report.measured_facts;
  const est = report.estimated_indicators;

  return (
    <div className="space-y-5">
      {/* Header & Download Actions */}
      <div className="sp-card flex flex-wrap items-center justify-between gap-3 p-5">
        <div>
          <h2 className="text-base font-bold">Student Intelligence Summary</h2>
          <p className="mt-0.5 flex items-center gap-1.5 text-xs opacity-70">
            <ShieldCheck className="h-3.5 w-3.5 text-emerald-500" />
            Advisory only — missing records are never treated as poor performance.
          </p>
        </div>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => downloadReport("csv")}
            className="flex items-center gap-1.5 rounded-xl border border-slate-200 px-3 py-1.5 text-xs font-semibold hover:bg-slate-500/10 dark:border-slate-700"
          >
            <Download className="h-3.5 w-3.5" /> CSV
          </button>
          <button
            type="button"
            onClick={() => downloadReport("json")}
            className="sp-btn-accent flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-semibold"
          >
            <Download className="h-3.5 w-3.5" /> JSON
          </button>
        </div>
      </div>

      {/* Measured Facts (Strictly separated from estimates) */}
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <div className="sp-card p-4">
          <div className="text-xs opacity-65">Measured Attendance</div>
          <div className="mt-1 text-2xl font-bold">{mf.attendance_pct !== null ? `${mf.attendance_pct}%` : "No data"}</div>
        </div>
        <div className="sp-card p-4">
          <div className="text-xs opacity-65">Measured GPA</div>
          <div className="mt-1 text-2xl font-bold">{mf.gpa !== null ? mf.gpa.toFixed(2) : "No data"}</div>
        </div>
        <div className="sp-card p-4">
          <div className="text-xs opacity-65">Task Completion</div>
          <div className="mt-1 text-2xl font-bold">{mf.task_completion_pct !== null ? `${mf.task_completion_pct}%` : "No data"}</div>
        </div>
        <div className="sp-card p-4">
          <div className="text-xs opacity-65">Due Next 7 Days</div>
          <div className="mt-1 text-2xl font-bold">{mf.workload_hours_next_7d}h</div>
        </div>
      </div>

      {/* Estimated Advisory Indicator */}
      <div className="sp-card p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide opacity-65">
              <Info className="h-3.5 w-3.5" /> Estimated Indicator (Advisory Only)
            </div>
            <div className="mt-1 text-lg font-bold capitalize">
              {est.support_level.replace(/_/g, " ")}
              {est.support_indicator_score !== null ? ` · ${est.support_indicator_score}/100` : ""}
            </div>
          </div>
          <span className="rounded-full bg-slate-500/10 px-3 py-1 text-xs font-semibold">
            Data Coverage: {est.data_coverage_pct}%
          </span>
        </div>

        {est.contributing_factors.length > 0 && (
          <div className="mt-4 space-y-2">
            {est.contributing_factors.map((f: any) => (
              <div key={f.factor} className="rounded-xl border border-slate-200/70 p-3 text-xs dark:border-slate-700/70">
                <div className="flex flex-wrap justify-between gap-2 font-semibold">
                  <span>{f.factor} ({f.measured_value})</span>
                  <span>Weight {f.weight_pct}% · +{f.contribution_points} pts</span>
                </div>
                <p className="mt-1 opacity-75">{f.explanation}</p>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Weak Subjects & Advisory Recommendations */}
      <div className="grid gap-4 lg:grid-cols-2">
        <div className="sp-card p-5">
          <h3 className="text-sm font-bold">Subjects Needing Extra Review</h3>
          {report.weak_subjects.length === 0 ? (
            <p className="mt-2 text-xs opacity-65">No weak subjects flagged from recorded data.</p>
          ) : (
            <ul className="mt-3 space-y-2 text-xs">
              {report.weak_subjects.map((ws: any) => (
                <li key={ws.course_id} className="rounded-xl border border-amber-500/25 bg-amber-500/5 p-3">
                  <div className="font-semibold">{ws.course_code} — {ws.course_name}</div>
                  <div className="mt-0.5 opacity-80">{ws.reasons.join(" · ")}</div>
                </li>
              ))}
            </ul>
          )}
        </div>
        <div className="sp-card p-5">
          <h3 className="text-sm font-bold">Personalized Study Suggestions</h3>
          <ul className="mt-3 space-y-2 text-xs">
            {report.recommendations.map((rec: any, i: number) => (
              <li key={i} className="rounded-xl border border-slate-200/70 p-3 dark:border-slate-700/70">
                <div className="font-semibold">{rec.title}</div>
                <div className="mt-0.5 opacity-75">{rec.detail}</div>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
}
