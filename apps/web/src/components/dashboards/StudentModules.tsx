"use client";

import React, { useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Award, CheckCircle2, Lightbulb, Plus, Trash2, Users } from "lucide-react";
import { CourseDTO, TaskDTO } from "@/lib/services";
import { DataTable, EmptyState, PageHeader, StatCard } from "../shared/AppUI";

export function AnalyticsChartsPanel({
  tasks,
  courses,
  analytics,
  accent,
}: {
  tasks: TaskDTO[];
  courses: CourseDTO[];
  analytics: any;
  accent: string;
}) {
  const courseData = useMemo(() => {
    return courses.map((c) => {
      const ct = tasks.filter((t) => t.course_code === c.code);
      const done = ct.filter((t) => t.status !== "pending").length;
      const pending = ct.filter((t) => t.status === "pending").length;
      return { name: c.code, Completed: done, Pending: pending };
    });
  }, [courses, tasks]);

  const statusData = [
    { name: "Completed", value: analytics?.completed_tasks ?? 0, color: "#10b981" },
    { name: "Pending", value: Math.max(0, (analytics?.pending_tasks ?? 0) - (analytics?.overdue_tasks ?? 0)), color: "#f59e0b" },
    { name: "Overdue", value: analytics?.overdue_tasks ?? 0, color: "#ef4444" },
  ].filter((x) => x.value > 0);

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <div className="sp-card rounded-2xl p-6">
        <h3 className="mb-4 text-base font-bold">Course Progress (Recharts)</h3>
        {courseData.length === 0 ? (
          <p className="py-12 text-center text-sm opacity-60">Add courses and tasks to see live charts.</p>
        ) : (
          <div className="h-60 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={courseData}>
                <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.15} />
                <XAxis dataKey="name" fontSize={12} />
                <YAxis allowDecimals={false} fontSize={12} />
                <Tooltip />
                <Bar dataKey="Completed" fill="#10b981" radius={[6, 6, 0, 0]} />
                <Bar dataKey="Pending" fill={accent} radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>

      <div className="sp-card rounded-2xl p-6">
        <h3 className="mb-4 text-base font-bold">Task Distribution (Recharts)</h3>
        {statusData.length === 0 ? (
          <p className="py-12 text-center text-sm opacity-60">No tasks recorded yet.</p>
        ) : (
          <div className="h-60 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={statusData} dataKey="value" nameKey="name" innerRadius={55} outerRadius={85} paddingAngle={3}>
                  {statusData.map((entry) => (
                    <Cell key={entry.name} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>
    </div>
  );
}

const GRADE_POINTS: Record<string, number> = {
  A: 4.0, "A-": 3.7, "B+": 3.3, B: 3.0, "B-": 2.7, "C+": 2.3, C: 2.0, D: 1.0, F: 0.0,
};

export function AcademicToolsView({
  courses,
  tasks,
  inputCls,
}: {
  courses: CourseDTO[];
  tasks: TaskDTO[];
  inputCls: string;
}) {
  const [grades, setGrades] = useState<Record<string, string>>(() => {
    if (typeof window === "undefined") return {};
    try { return JSON.parse(localStorage.getItem("sp_grades") || "{}"); } catch { return {}; }
  });
  const [attendance, setAttendance] = useState<Record<string, { present: number; total: number }>>(() => {
    if (typeof window === "undefined") return {};
    try { return JSON.parse(localStorage.getItem("sp_attendance") || "{}"); } catch { return {}; }
  });
  const [skills, setSkills] = useState<string[]>(() => {
    if (typeof window === "undefined") return [];
    try { return JSON.parse(localStorage.getItem("sp_skills") || "[]"); } catch { return []; }
  });
  const [skillInput, setSkillInput] = useState("");
  const [groups, setGroups] = useState<{ name: string; course: string }[]>(() => {
    if (typeof window === "undefined") return [];
    try { return JSON.parse(localStorage.getItem("sp_groups") || "[]"); } catch { return []; }
  });
  const [groupName, setGroupName] = useState("");
  const [groupCourse, setGroupCourse] = useState("");

  const gpa = useMemo(() => {
    let pts = 0, creds = 0;
    courses.forEach((c) => {
      const g = grades[c.code];
      if (g && g in GRADE_POINTS) {
        pts += GRADE_POINTS[g] * c.credits;
        creds += c.credits;
      }
    });
    return creds > 0 ? (pts / creds).toFixed(2) : "—";
  }, [courses, grades]);

  const recommendations = useMemo(() => {
    const list: string[] = [];
    const overdue = tasks.filter((t) => t.status === "pending" && t.days_left < 0).length;
    const big = tasks.filter((t) => t.status === "pending" && t.remaining_hours >= 6);
    if (overdue > 0) list.push(`You have ${overdue} overdue task(s). Reschedule or complete them first.`);
    if (big.length > 0) list.push(`Split "${big[0].title}" (${big[0].remaining_hours}h) into smaller study blocks using Assistant.`);
    courses.forEach((c) => {
      const att = attendance[c.code];
      if (att && att.total >= 4 && att.present / att.total < 0.75) {
        list.push(`Attendance in ${c.code} is below 75% (${Math.round((att.present / att.total) * 100)}%).`);
      }
    });
    if (list.length === 0) list.push("Everything looks balanced right now. Keep up your steady study pace!");
    return list;
  }, [tasks, courses, attendance]);

  function saveGrade(code: string, g: string) {
    const next = { ...grades, [code]: g };
    setGrades(next);
    localStorage.setItem("sp_grades", JSON.stringify(next));
  }

  function markAtt(code: string, present: boolean) {
    const cur = attendance[code] || { present: 0, total: 0 };
    const next = {
      ...attendance,
      [code]: { present: cur.present + (present ? 1 : 0), total: cur.total + 1 },
    };
    setAttendance(next);
    localStorage.setItem("sp_attendance", JSON.stringify(next));
  }

  function addSkill(e: React.FormEvent) {
    e.preventDefault();
    const s = skillInput.trim();
    if (!s || skills.includes(s)) return;
    const next = [...skills, s];
    setSkills(next);
    setSkillInput("");
    localStorage.setItem("sp_skills", JSON.stringify(next));
  }

  function addGroup(e: React.FormEvent) {
    e.preventDefault();
    if (!groupName.trim()) return;
    const next = [...groups, { name: groupName.trim(), course: groupCourse.trim().toUpperCase() || "GENERAL" }];
    setGroups(next);
    setGroupName("");
    setGroupCourse("");
    localStorage.setItem("sp_groups", JSON.stringify(next));
  }

  return (
    <div className="space-y-6 sp-fade-up">
      <PageHeader
        title="GPA & Attendance"
        subtitle="Simple tracker for your grades, classes, skills, and study groups."
      />

      {/* Smart Recommendations */}
      <div className="sp-card rounded-2xl p-6">
        <h3 className="mb-3 flex items-center gap-2 text-base font-bold">
          <Lightbulb className="sp-text-accent h-4 w-4" /> Helpful Tips
        </h3>
        <ul className="space-y-2 text-sm">
          {recommendations.map((rec, i) => (
            <li key={i} className="flex items-start gap-2 rounded-xl bg-slate-500/5 px-3.5 py-2.5">
              <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-500" />
              <span>{rec}</span>
            </li>
          ))}
        </ul>
      </div>

      {/* GPA & Attendance */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <StatCard label="Calculated GPA" value={gpa} icon={Award} hint="Based on grades entered below" />
        <StatCard label="Active Courses" value={courses.length} icon={CheckCircle2} />
        <StatCard label="Study Groups" value={groups.length} icon={Users} />
      </div>

      {courses.length === 0 ? (
        <EmptyState title="No courses yet" description="Add courses in the Courses tab to track GPA and attendance." />
      ) : (
        <DataTable headers={["Course", "Credits", "Grade", "Attendance", "Quick Mark"]}>
          {courses.map((c) => {
            const att = attendance[c.code] || { present: 0, total: 0 };
            const pct = att.total > 0 ? Math.round((att.present / att.total) * 100) : 100;
            return (
              <tr key={c.id}>
                <td className="px-4 py-3 font-semibold">{c.code} — {c.name}</td>
                <td className="px-4 py-3 text-xs">{c.credits}</td>
                <td className="px-4 py-3">
                  <select className={inputCls} value={grades[c.code] || ""} onChange={(e) => saveGrade(c.code, e.target.value)}>
                    <option value="">—</option>
                    {Object.keys(GRADE_POINTS).map((g) => <option key={g} value={g}>{g}</option>)}
                  </select>
                </td>
                <td className="px-4 py-3 text-xs">
                  {att.total === 0 ? "No logs" : `${att.present}/${att.total} (${pct}%)`}
                </td>
                <td className="px-4 py-3 space-x-2">
                  <button type="button" onClick={() => markAtt(c.code, true)} className="rounded-lg bg-emerald-500/15 px-2.5 py-1 text-xs font-semibold text-emerald-500">Present</button>
                  <button type="button" onClick={() => markAtt(c.code, false)} className="rounded-lg bg-rose-500/15 px-2.5 py-1 text-xs font-semibold text-rose-500">Absent</button>
                </td>
              </tr>
            );
          })}
        </DataTable>
      )}

      {/* Skills & Study Groups */}
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="sp-card rounded-2xl p-6 space-y-4">
          <h3 className="text-base font-bold">Skills Profile</h3>
          <form onSubmit={addSkill} className="flex gap-2">
            <input className={`${inputCls} flex-1`} placeholder="Add a skill (e.g. Python, Calculus)…" value={skillInput} onChange={(e) => setSkillInput(e.target.value)} />
            <button className="sp-btn-accent inline-flex items-center gap-1 rounded-xl px-4 py-2 text-sm font-semibold"><Plus className="h-4 w-4" /> Add</button>
          </form>
          <div className="flex flex-wrap gap-2">
            {skills.length === 0 ? (
              <span className="text-xs opacity-60">No skills added yet.</span>
            ) : (
              skills.map((s) => (
                <span key={s} className="sp-bg-accent-soft sp-text-accent inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold">
                  {s}
                  <button type="button" onClick={() => {
                    const next = skills.filter((x) => x !== s);
                    setSkills(next);
                    localStorage.setItem("sp_skills", JSON.stringify(next));
                  }} aria-label={`Remove ${s}`}>×</button>
                </span>
              ))
            )}
          </div>
        </div>

        <div className="sp-card rounded-2xl p-6 space-y-4">
          <h3 className="text-base font-bold">Study Groups</h3>
          <form onSubmit={addGroup} className="flex flex-wrap gap-2">
            <input className={`${inputCls} flex-1`} placeholder="Group name" value={groupName} onChange={(e) => setGroupName(e.target.value)} />
            <input className={`${inputCls} w-28`} placeholder="Course" value={groupCourse} onChange={(e) => setGroupCourse(e.target.value)} />
            <button className="sp-btn-accent inline-flex items-center gap-1 rounded-xl px-4 py-2 text-sm font-semibold"><Plus className="h-4 w-4" /> Create</button>
          </form>
          <div className="space-y-2">
            {groups.length === 0 ? (
              <span className="text-xs opacity-60">No study groups yet.</span>
            ) : (
              groups.map((g, i) => (
                <div key={`${g.name}-${i}`} className="flex items-center justify-between rounded-xl border border-slate-200/60 px-3.5 py-2.5 text-sm dark:border-slate-800">
                  <span><b>{g.name}</b> <span className="text-xs opacity-60">({g.course})</span></span>
                  <button type="button" onClick={() => {
                    const next = groups.filter((_, idx) => idx !== i);
                    setGroups(next);
                    localStorage.setItem("sp_groups", JSON.stringify(next));
                  }} className="rounded-lg bg-rose-500/15 p-1 text-rose-500"><Trash2 className="h-3.5 w-3.5" /></button>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
