"use client";

import React, { useState } from "react";
import { BookOpen, Building2, CheckCircle2, ShieldCheck, Users } from "lucide-react";
import { StudyPilotService } from "@/lib/services";
import { DataTable, PageHeader, StatCard } from "../shared/AppUI";

export function AdminTeacherConsole({
  userRole,
  instStats,
  instUsers,
  departments,
  auditLogs,
  inputCls,
  onRefresh,
  notify,
}: {
  userRole: string;
  instStats: any;
  instUsers: any[];
  departments: { id: number; name: string }[];
  auditLogs: any[];
  inputCls: string;
  onRefresh: () => void;
  notify: (msg: string, kind?: "ok" | "err") => void;
}) {
  const [deptName, setDeptName] = useState("");
  const isAdmin = ["dept_admin", "inst_admin", "super_admin"].includes(userRole);
  const canEditRoles = ["inst_admin", "super_admin"].includes(userRole);

  async function addDepartment(e: React.FormEvent) {
    e.preventDefault();
    if (!deptName.trim()) return;
    try {
      await StudyPilotService.createDepartment(deptName.trim());
      setDeptName("");
      notify("Department added");
      onRefresh();
    } catch (err: any) {
      notify(err.message, "err");
    }
  }

  async function updateRole(userId: number, role: string) {
    try {
      await StudyPilotService.updateUserRole(userId, role);
      notify("User role updated");
      onRefresh();
    } catch (err: any) {
      notify(err.message, "err");
    }
  }

  return (
    <div className="space-y-6 sp-fade-up">
      <PageHeader
        title={isAdmin ? "Institution & Admin Console" : "Teacher Workspace"}
        subtitle={`Signed in with ${userRole.replace("_", " ")} permissions.`}
      />

      {instStats && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <StatCard label="Users" value={instStats.users} icon={Users} />
          <StatCard label="Courses" value={instStats.courses} icon={BookOpen} />
          <StatCard label="Total Tasks" value={instStats.tasks_total} icon={ShieldCheck} />
          <StatCard label="Completed Tasks" value={instStats.tasks_completed} icon={CheckCircle2} />
        </div>
      )}

      {isAdmin && (
        <div className="sp-card rounded-2xl p-6 space-y-4">
          <h3 className="flex items-center gap-2 text-base font-bold">
            <Building2 className="sp-text-accent h-4 w-4" /> Departments
          </h3>
          <form onSubmit={addDepartment} className="flex flex-wrap gap-2">
            <input className={`${inputCls} flex-1`} placeholder="New department (e.g. Computer Science)" value={deptName} onChange={(e) => setDeptName(e.target.value)} />
            <button className="sp-btn-accent rounded-xl px-4 py-2 text-sm font-semibold">+ Add Department</button>
          </form>
          <div className="flex flex-wrap gap-2">
            {departments.length === 0 ? (
              <span className="text-xs opacity-60">No departments created yet.</span>
            ) : (
              departments.map((d) => (
                <span key={d.id} className="sp-bg-accent-soft sp-text-accent rounded-full px-3 py-1 text-xs font-semibold">
                  {d.name}
                </span>
              ))
            )}
          </div>
        </div>
      )}

      {isAdmin && (
        <div className="space-y-3">
          <h3 className="text-base font-bold">Users &amp; Role Governance</h3>
          <DataTable headers={["Name", "Username", "Email", "Role"]}>
            {instUsers.map((u) => (
              <tr key={u.id}>
                <td className="px-4 py-3 font-semibold">{u.name}</td>
                <td className="px-4 py-3 text-xs">@{u.username}</td>
                <td className="px-4 py-3 text-xs">{u.email}</td>
                <td className="px-4 py-3">
                  {canEditRoles ? (
                    <select className={inputCls} value={u.role} onChange={(e) => updateRole(u.id, e.target.value)}>
                      {["student", "teacher", "dept_admin", "inst_admin", "super_admin"].map((r) => (
                        <option key={r} value={r}>{r}</option>
                      ))}
                    </select>
                  ) : (
                    <span className="sp-bg-accent-soft sp-text-accent rounded-full px-2.5 py-0.5 text-xs font-semibold capitalize">
                      {u.role}
                    </span>
                  )}
                </td>
              </tr>
            ))}
          </DataTable>
        </div>
      )}

      {isAdmin && (
        <div className="sp-card rounded-2xl p-6 space-y-2">
          <h3 className="mb-2 text-base font-bold">Audit Logs</h3>
          {auditLogs.length === 0 ? (
            <p className="text-xs opacity-60">No audit entries yet.</p>
          ) : (
            auditLogs.map((l) => (
              <div key={l.id} className="flex flex-wrap justify-between gap-2 rounded-lg bg-slate-500/5 px-3 py-2 text-xs">
                <span><b>{l.action}</b> {l.details && `— ${l.details}`}</span>
                <span className="opacity-50">{String(l.created_at).slice(0, 19)}</span>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
}
