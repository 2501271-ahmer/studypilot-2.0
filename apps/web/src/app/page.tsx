"use client";

import { useEffect, useMemo, useState } from "react";
import {
  Award,
  Bell,
  BookOpen,
  Calendar,
  CheckCircle2,
  ChevronDown,
  Clock,
  Cpu,
  Eye,
  EyeOff,
  GraduationCap,
  LayoutDashboard,
  ListTodo,
  LogOut,
  Megaphone,
  Moon,
  Palette,
  Pencil,
  Plus,
  RotateCcw,
  RotateCw,
  Search,
  Settings,
  ShieldCheck,
  Sparkles,
  Sun,
  Trash2,
  TrendingUp,
} from "lucide-react";
import { getToken, setToken } from "@/lib/api";
import { StudyPilotService } from "@/lib/services";
import LandingPage from "@/components/LandingPage";
import CyberRain from "@/components/CyberRain";
import { Breadcrumbs, ErrorBoundary, PageHeader } from "@/components/shared/AppUI";
import { AcademicToolsView } from "@/components/dashboards/StudentModules";
import { AdminTeacherConsole } from "@/components/dashboards/TeacherAdminViews";
import { IntelligencePanel, SupportQueuePanel } from "@/components/dashboards/IntelligencePanel";

type User = { id: number; name: string; username: string; email?: string; role: string };
type Course = { id: number; code: string; name: string; credits: number; difficulty: number };
type Task = {
  id: number;
  course_code: string;
  title: string;
  deadline: string;
  days_left: number;
  estimated_hours: number;
  remaining_hours: number;
  difficulty: number;
  credit_hours: number;
  status: string;
  score: number;
  overdue_risk_pct: number;
};

type NavTab = "dashboard" | "tasks" | "courses" | "tracker" | "assistant" | "updates" | "admin" | "settings";
type ThemeMode = "light" | "dark" | "cyber";

const COLOR_PRESETS = [
  { name: "Academic Navy", value: "#0b3f7e" },
  { name: "Royal Blue", value: "#2563eb" },
  { name: "Emerald", value: "#059669" },
  { name: "Purple", value: "#7c3aed" },
  { name: "Rose", value: "#e11d48" },
  { name: "Amber", value: "#d97706" },
  { name: "Cyber Green", value: "#00ff9d" },
  { name: "Cyber Cyan", value: "#22d3ee" },
];

function applyThemeToDom(mode: ThemeMode, accent: string) {
  const root = document.documentElement;
  root.classList.remove("dark", "cyber");
  if (mode === "dark") root.classList.add("dark");
  if (mode === "cyber") root.classList.add("cyber");
  root.style.setProperty("--sp-accent", accent);
  root.style.setProperty("--sp-accent-hover", accent);
  root.style.setProperty("--sp-accent-soft", `${accent}1a`);
}

function DonutChart({
  done,
  pending,
  overdue,
  onSelect,
}: {
  done: number;
  pending: number;
  overdue: number;
  onSelect?: (filter: "all" | "pending" | "done") => void;
}) {
  const [hovered, setHovered] = useState<"done" | "pending" | "overdue" | null>(null);
  const total = done + pending + overdue;
  const r = 54;
  const c = 2 * Math.PI * r;
  const safeTotal = total || 1;
  const activePending = Math.max(0, pending);
  const dLen = (done / safeTotal) * c;
  const pLen = (activePending / safeTotal) * c;
  const oLen = (overdue / safeTotal) * c;

  const pct = (v: number) => (total === 0 ? 0 : Math.round((v / total) * 100));
  const centerLabel =
    hovered === "done"
      ? `${pct(done)}%`
      : hovered === "pending"
      ? `${pct(activePending)}%`
      : hovered === "overdue"
      ? `${pct(overdue)}%`
      : `${total}`;
  const centerSub =
    hovered === "done"
      ? "Completed"
      : hovered === "pending"
      ? "Pending"
      : hovered === "overdue"
      ? "Overdue"
      : "Total";

  const items: { key: "done" | "pending" | "overdue"; label: string; count: number; color: string; dot: string; filter: "done" | "pending" | "all" }[] = [
    { key: "done", label: "Completed", count: done, color: "#10b981", dot: "bg-emerald-500", filter: "done" },
    { key: "pending", label: "Pending", count: activePending, color: "#f59e0b", dot: "bg-amber-500", filter: "pending" },
    { key: "overdue", label: "Overdue", count: overdue, color: "#ef4444", dot: "bg-rose-500", filter: "pending" },
  ];

  return (
    <div className="flex flex-wrap items-center justify-center gap-7 py-2">
      <div className="relative h-36 w-36">
        <svg viewBox="0 0 140 140" className="h-full w-full -rotate-90" role="img" aria-label="Task status breakdown chart">
          <circle cx="70" cy="70" r={r} fill="none" stroke="currentColor" strokeOpacity="0.1" strokeWidth="16" />
          {total > 0 && (
            <>
              <circle
                cx="70"
                cy="70"
                r={r}
                fill="none"
                stroke="#10b981"
                strokeWidth={hovered === "done" ? 21 : 16}
                strokeDasharray={`${dLen} ${c}`}
                strokeDashoffset={0}
                className="cursor-pointer transition-all duration-200"
                onMouseEnter={() => setHovered("done")}
                onMouseLeave={() => setHovered(null)}
                onClick={() => onSelect?.("done")}
              />
              <circle
                cx="70"
                cy="70"
                r={r}
                fill="none"
                stroke="#f59e0b"
                strokeWidth={hovered === "pending" ? 21 : 16}
                strokeDasharray={`${pLen} ${c}`}
                strokeDashoffset={-dLen}
                className="cursor-pointer transition-all duration-200"
                onMouseEnter={() => setHovered("pending")}
                onMouseLeave={() => setHovered(null)}
                onClick={() => onSelect?.("pending")}
              />
              <circle
                cx="70"
                cy="70"
                r={r}
                fill="none"
                stroke="#ef4444"
                strokeWidth={hovered === "overdue" ? 21 : 16}
                strokeDasharray={`${oLen} ${c}`}
                strokeDashoffset={-(dLen + pLen)}
                className="cursor-pointer transition-all duration-200"
                onMouseEnter={() => setHovered("overdue")}
                onMouseLeave={() => setHovered(null)}
                onClick={() => onSelect?.("pending")}
              />
            </>
          )}
        </svg>
        <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center text-center">
          <span className="text-[11px] opacity-60">{centerSub}</span>
          <span className="text-2xl font-bold">{centerLabel}</span>
        </div>
      </div>
      <div className="space-y-1.5 text-sm">
        {items.map((item) => (
          <button
            key={item.key}
            type="button"
            onMouseEnter={() => setHovered(item.key)}
            onMouseLeave={() => setHovered(null)}
            onClick={() => onSelect?.(item.filter)}
            className={`flex w-full items-center gap-2.5 rounded-lg px-2.5 py-1.5 text-left transition ${
              hovered === item.key ? "bg-slate-500/10" : "hover:bg-slate-500/5"
            }`}
          >
            <span className={`h-2.5 w-3.5 rounded-full ${item.dot}`} />
            <span className="opacity-75">{item.label}:</span>
            <b>{item.count}</b>
            <span className="ml-1 text-xs opacity-50">({pct(item.count)}%)</span>
          </button>
        ))}
      </div>
    </div>
  );
}

function WeeklyAreaChart({
  tasks,
  accent,
  onSelectDate,
}: {
  tasks: Task[];
  accent: string;
  onSelectDate?: (dateStr: string) => void;
}) {
  const [mode, setMode] = useState<"hours" | "progress">("hours");
  const [activeIdx, setActiveIdx] = useState<number | null>(null);

  const dayNames = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];

  const points = useMemo(() => {
    const today = new Date();
    today.setHours(0, 0, 0, 0);

    if (mode === "hours") {
      // Real remaining workload hours due across today + next 6 days
      return Array.from({ length: 7 }, (_, i) => {
        const d = new Date(today);
        d.setDate(today.getDate() + i);
        const iso = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
        const dueTasks = tasks.filter((t) => t.status === "pending" && t.deadline === iso);
        const hrs = dueTasks.reduce((sum, t) => sum + (t.remaining_hours || 0), 0);
        return {
          label: i === 0 ? "Today" : dayNames[d.getDay()],
          fullDate: iso,
          val: Math.round(hrs * 10) / 10,
          count: dueTasks.length,
          sample: dueTasks[0]?.title || "",
        };
      });
    }

    // Real cumulative completion % by weekday (Mon–Sat) across all student tasks
    const order = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
    const totalTasks = tasks.length;
    let runningDone = 0;
    return order.map((dayLabel, idx) => {
      const targetDay = (idx + 1) % 7; // Mon=1 .. Sat=6, Sun=0
      const dayTasks = tasks.filter((t) => {
        const dt = new Date(`${t.deadline}T00:00:00`);
        return !Number.isNaN(dt.getTime()) && dt.getDay() === targetDay;
      });
      const dayDone = dayTasks.filter((t) => t.status !== "pending").length;
      runningDone += dayDone;
      const pct = totalTasks > 0 ? Math.round((runningDone / totalTasks) * 100) : 0;
      return {
        label: dayLabel,
        fullDate: "",
        val: pct,
        count: dayTasks.length,
        sample: dayTasks[0]?.title || "",
      };
    });
  }, [tasks, mode]);

  const maxVal = useMemo(() => {
    if (mode === "progress") return 100;
    const peak = Math.max(...points.map((p) => p.val), 0);
    return peak <= 0 ? 4 : Math.ceil(peak * 1.25);
  }, [points, mode]);

  const W = 400;
  const H = 175;
  const padL = 40;
  const padB = 28;
  const padT = 18;
  const padR = 16;
  const innerW = W - padL - padR;
  const innerH = H - padT - padB;

  const coords = points.map((p, i) => ({
    x: padL + (i / Math.max(1, points.length - 1)) * innerW,
    y: padT + (1 - Math.min(maxVal, p.val) / maxVal) * innerH,
    ...p,
  }));

  const line = coords.map((p, i) => `${i === 0 ? "M" : "L"} ${p.x} ${p.y}`).join(" ");
  const area = `${line} L ${coords[coords.length - 1].x} ${padT + innerH} L ${coords[0].x} ${padT + innerH} Z`;
  const midVal = Math.round((maxVal / 2) * 10) / 10;
  const unit = mode === "progress" ? "%" : "h";
  const active = activeIdx !== null ? coords[activeIdx] : null;
  const totalShown = points.reduce((s, p) => s + p.count, 0);

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-xs opacity-65">
          {mode === "hours"
            ? `${totalShown} pending task(s) due in next 7 days`
            : "Live completion progress across your deadlines"}
        </span>
        <div className="flex rounded-lg border border-slate-200/70 p-0.5 text-[11px] font-semibold dark:border-slate-700">
          <button
            type="button"
            onClick={() => { setMode("hours"); setActiveIdx(null); }}
            className={`rounded-md px-2.5 py-1 transition ${mode === "hours" ? "sp-btn-accent" : "opacity-65 hover:opacity-100"}`}
          >
            Hours Due
          </button>
          <button
            type="button"
            onClick={() => { setMode("progress"); setActiveIdx(null); }}
            className={`rounded-md px-2.5 py-1 transition ${mode === "progress" ? "sp-btn-accent" : "opacity-65 hover:opacity-100"}`}
          >
            Completion %
          </button>
        </div>
      </div>

      <div className="relative">
        <svg viewBox={`0 0 ${W} ${H}`} className="w-full" role="img" aria-label="Interactive weekly study chart">
          <defs>
            <linearGradient id="spDashArea" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor={accent} stopOpacity="0.28" />
              <stop offset="100%" stopColor={accent} stopOpacity="0.02" />
            </linearGradient>
          </defs>
          {[0, midVal, maxVal].map((v) => {
            const y = padT + (1 - v / maxVal) * innerH;
            return (
              <g key={v}>
                <line x1={padL} y1={y} x2={W - padR} y2={y} stroke="currentColor" strokeOpacity="0.09" strokeWidth="1" />
                <text x={padL - 8} y={y + 4} textAnchor="end" fontSize="10" fill="currentColor" fillOpacity="0.55">
                  {v}{unit}
                </text>
              </g>
            );
          })}

          {active && (
            <line
              x1={active.x}
              y1={padT}
              x2={active.x}
              y2={padT + innerH}
              stroke={accent}
              strokeOpacity="0.4"
              strokeDasharray="3 3"
              strokeWidth="1.5"
            />
          )}

          <path d={area} fill="url(#spDashArea)" className="transition-all duration-300" />
          <path d={line} fill="none" stroke={accent} strokeWidth="2.5" strokeLinejoin="round" strokeLinecap="round" className="transition-all duration-300" />

          {coords.map((p, i) => {
            const isActive = activeIdx === i;
            return (
              <g
                key={`${p.label}-${i}`}
                className="cursor-pointer"
                onMouseEnter={() => setActiveIdx(i)}
                onMouseLeave={() => setActiveIdx(null)}
                onClick={() => {
                  setActiveIdx(i);
                  if (mode === "hours" && p.count > 0 && p.fullDate) {
                    onSelectDate?.(p.fullDate);
                  }
                }}
              >
                {/* Invisible wider hit zone so hovering is effortless */}
                <rect x={p.x - 24} y={padT} width="48" height={innerH + 22} fill="transparent" />
                {isActive && <circle cx={p.x} cy={p.y} r="9" fill={accent} fillOpacity="0.22" />}
                <circle
                  cx={p.x}
                  cy={p.y}
                  r={isActive ? 6 : 4.5}
                  fill={accent}
                  stroke="#ffffff"
                  strokeWidth="2"
                  className="transition-all duration-150"
                />
                <text
                  x={p.x}
                  y={H - 8}
                  textAnchor="middle"
                  fontSize="10.5"
                  fontWeight={isActive ? "700" : "400"}
                  fill="currentColor"
                  fillOpacity={isActive ? 0.95 : 0.6}
                >
                  {p.label}
                </text>
              </g>
            );
          })}
        </svg>

        {active && (
          <div className="sp-card pointer-events-none absolute right-2 top-1 rounded-xl px-3 py-2 text-xs shadow-lg">
            <div className="font-bold">
              {active.label} {active.fullDate && <span className="font-normal opacity-60">({active.fullDate})</span>}
            </div>
            <div className="mt-0.5 sp-text-accent font-semibold">
              {active.val}{unit} · {active.count} task(s)
            </div>
            {active.sample && <div className="mt-0.5 max-w-[180px] truncate opacity-70">{active.sample}</div>}
          </div>
        )}
      </div>

      {active && (
        <div className="flex items-center justify-between rounded-xl bg-slate-500/5 px-3 py-2 text-xs">
          <span>
            <b>{active.label}:</b> {active.val}{unit} across {active.count} task(s)
            {active.sample ? ` — ${active.sample}` : ""}
          </span>
          {mode === "hours" && active.count > 0 && active.fullDate && (
            <button
              type="button"
              onClick={() => onSelectDate?.(active.fullDate)}
              className="sp-text-accent font-semibold hover:underline"
            >
              View tasks →
            </button>
          )}
        </div>
      )}
    </div>
  );
}

export default function StudyPilotPortal() {
  const [user, setUser] = useState<User | null>(null);
  const [view, setView] = useState<"landing" | "auth">("landing");
  const [authMode, setAuthMode] = useState<"login" | "register" | "forgot">("login");
  const [selectedRole, setSelectedRole] = useState<"student" | "teacher" | "admin">("student");
  const [showPw, setShowPw] = useState(false);
  const [authForm, setAuthForm] = useState({ name: "", username: "", email: "", password: "" });
  const [forgotForm, setForgotForm] = useState({ step: 1, username: "", email: "", otp: "", token: "", newPassword: "" });

  const [themeMode, setThemeMode] = useState<ThemeMode>("light");
  const [accentColor, setAccentColor] = useState<string>("#0b3f7e");

  const [msg, setMsg] = useState<{ text: string; kind: "ok" | "err" } | null>(null);
  const [tab, setTab] = useState<NavTab>("dashboard");
  const [menuOpen, setMenuOpen] = useState(false);

  const [courses, setCourses] = useState<Course[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [analytics, setAnalytics] = useState<any>(null);
  const [graph, setGraph] = useState<any>(null);
  const [mlStatus, setMlStatus] = useState<any>(null);
  const [mlPreds, setMlPreds] = useState<any[]>([]);

  const [profile, setProfile] = useState("classic");
  const [taskFilter, setTaskFilter] = useState<"all" | "pending" | "done">("pending");
  const [searchQ, setSearchQ] = useState("");
  const [newCourse, setNewCourse] = useState({ code: "", name: "", credits: 3, difficulty: 2 });
  const [newTask, setNewTask] = useState({ course_code: "", title: "", deadline: "2026-12-30", estimated_hours: 3, difficulty: 2 });
  const [editingTask, setEditingTask] = useState<Task | null>(null);
  const [prereq, setPrereq] = useState({ prereq_code: "", course_code: "" });

  const [aiInput, setAiInput] = useState("");
  const [aiChat, setAiChat] = useState<{ role: "user" | "bot"; text: string }[]>([
    { role: "bot", text: "Hi! I am your StudyPilot assistant. Ask me anything about your tasks, or split a big project below." },
  ]);
  const [bdTitle, setBdTitle] = useState("");
  const [bdHours, setBdHours] = useState(6);
  const [bdResult, setBdResult] = useState<{ step: number; title: string; estimated_hours: number }[]>([]);

  const [announcements, setAnnouncements] = useState<any[]>([]);
  const [newAnn, setNewAnn] = useState({ title: "", body: "" });
  const [notes, setNotes] = useState<any[]>([]);
  const [newNote, setNewNote] = useState({ course_code: "GENERAL", title: "", content: "" });
  const [instStats, setInstStats] = useState<any>(null);
  const [instUsers, setInstUsers] = useState<any[]>([]);
  const [departments, setDepartments] = useState<{ id: number; name: string }[]>([]);
  const [auditLogs, setAuditLogs] = useState<any[]>([]);

  const notify = (text: string, kind: "ok" | "err" = "ok") => {
    setMsg({ text, kind });
    setTimeout(() => setMsg(null), 4000);
  };

  // Load saved theme & custom color on mount
  useEffect(() => {
    const savedMode = (localStorage.getItem("sp_theme") as ThemeMode) || "light";
    const savedAccent = localStorage.getItem("sp_accent") || (savedMode === "cyber" ? "#00ff9d" : "#0b3f7e");
    const validMode: ThemeMode = savedMode === "dark" || savedMode === "cyber" ? savedMode : "light";
    setThemeMode(validMode);
    setAccentColor(savedAccent);
    applyThemeToDom(validMode, savedAccent);
  }, []);

  const changeTheme = (mode: ThemeMode) => {
    setThemeMode(mode);
    localStorage.setItem("sp_theme", mode);
    let nextAccent = accentColor;
    if (mode === "cyber" && (accentColor === "#0b3f7e" || accentColor === "#2563eb")) {
      nextAccent = "#00ff9d";
    } else if (mode !== "cyber" && (accentColor === "#00ff9d" || accentColor === "#22d3ee")) {
      nextAccent = "#0b3f7e";
    }
    setAccentColor(nextAccent);
    localStorage.setItem("sp_accent", nextAccent);
    applyThemeToDom(mode, nextAccent);
  };

  const changeAccent = (color: string) => {
    setAccentColor(color);
    localStorage.setItem("sp_accent", color);
    applyThemeToDom(themeMode, color);
  };

  async function loadAll(selectedProfile = profile) {
    try {
      const [me, cs, ts, an, gr, ms, mp, anns, nts] = await Promise.all([
        StudyPilotService.me(),
        StudyPilotService.listCourses(),
        StudyPilotService.listTasks(selectedProfile),
        StudyPilotService.analytics(),
        StudyPilotService.graph(),
        StudyPilotService.mlStatus(),
        StudyPilotService.mlPredictions(),
        StudyPilotService.listAnnouncements().catch(() => []),
        StudyPilotService.listNotes().catch(() => []),
      ]);
      setUser(me);
      setCourses(cs);
      setTasks(ts);
      setAnalytics(an);
      setGraph(gr);
      setMlStatus(ms);
      setMlPreds(mp.predictions || []);
      setAnnouncements(anns || []);
      setNotes(nts || []);
      if (cs.length && !newTask.course_code) {
        setNewTask((p) => ({ ...p, course_code: cs[0].code }));
      }
      if (["teacher", "dept_admin", "inst_admin", "super_admin"].includes(me.role)) {
        const [st, us, depts, al] = await Promise.all([
          StudyPilotService.institutionStats().catch(() => null),
          StudyPilotService.listUsers().catch(() => []),
          StudyPilotService.listDepartments().catch(() => []),
          StudyPilotService.auditLogs(20).catch(() => []),
        ]);
        setInstStats(st);
        setInstUsers(us || []);
        setDepartments(depts || []);
        setAuditLogs(al || []);
      }
    } catch {
      setToken("");
      setUser(null);
    }
  }

  useEffect(() => {
    if (getToken()) loadAll();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function handleAuth(e: React.FormEvent) {
    e.preventDefault();
    if (authMode === "register") {
      if (authForm.username.trim().length < 3) {
        notify("Username must be at least 3 characters", "err");
        return;
      }
      if (authForm.password.length < 8) {
        notify("Password must be at least 8 characters", "err");
        return;
      }
    }
    try {
      const res =
        authMode === "login"
          ? await StudyPilotService.login(authForm.username.trim(), authForm.password, selectedRole)
          : await StudyPilotService.register({ ...authForm, username: authForm.username.trim(), email: authForm.email.trim(), role: selectedRole === "teacher" ? "teacher" : "student" });
      setToken(res.access_token);
      await loadAll();
    } catch (err: any) {
      notify(err.message || "Authentication failed", "err");
    }
  }

  async function handleLogout() {
    try {
      await StudyPilotService.logout();
    } catch {
      // Clear local session even if token already expired
    }
    setToken("");
    setUser(null);
    setMenuOpen(false);
    setView("landing");
  }

  async function handleForgot(e: React.FormEvent) {
    e.preventDefault();
    try {
      if (forgotForm.step === 1) {
        const res = await StudyPilotService.forgotStart(forgotForm.username, forgotForm.email);
        notify(`Reset code sent to ${res.masked_email}`);
        setForgotForm((p) => ({ ...p, step: 2 }));
      } else if (forgotForm.step === 2) {
        const res = await StudyPilotService.forgotVerify(forgotForm.username, forgotForm.otp);
        notify("Code verified — enter a new password");
        setForgotForm((p) => ({ ...p, step: 3, token: res.reset_token }));
      } else {
        await StudyPilotService.forgotReset(forgotForm.username, forgotForm.token, forgotForm.newPassword);
        notify("Password updated! You can now sign in.");
        setForgotForm({ step: 1, username: "", email: "", otp: "", token: "", newPassword: "" });
        setAuthMode("login");
      }
    } catch (err: any) {
      notify(err.message, "err");
    }
  }

  async function addCourse(e: React.FormEvent) {
    e.preventDefault();
    try {
      await StudyPilotService.createCourse(newCourse);
      setNewCourse({ code: "", name: "", credits: 3, difficulty: 2 });
      notify("Course added");
      loadAll();
    } catch (err: any) {
      notify(err.message, "err");
    }
  }

  async function deleteCourse(id: number) {
    try {
      await StudyPilotService.deleteCourse(id, true);
      notify("Course removed");
      loadAll();
    } catch (err: any) {
      notify(err.message, "err");
    }
  }

  async function addTask(e: React.FormEvent) {
    e.preventDefault();
    try {
      await StudyPilotService.createTask(newTask);
      setNewTask((p) => ({ ...p, title: "" }));
      notify("Task added");
      loadAll();
    } catch (err: any) {
      notify(err.message, "err");
    }
  }

  async function saveEditTask(e: React.FormEvent) {
    e.preventDefault();
    if (!editingTask) return;
    try {
      await StudyPilotService.updateTask(editingTask.id, {
        title: editingTask.title,
        deadline: editingTask.deadline,
        estimated_hours: editingTask.estimated_hours,
        remaining_hours: editingTask.remaining_hours,
        difficulty: editingTask.difficulty,
      });
      setEditingTask(null);
      notify("Task updated");
      loadAll();
    } catch (err: any) {
      notify(err.message, "err");
    }
  }

  async function completeTask(id: number) {
    await StudyPilotService.completeTask(id);
    notify("Nice work! Task completed");
    loadAll();
  }

  async function deleteTask(id: number) {
    await StudyPilotService.deleteTask(id);
    notify("Task deleted (Undo available)");
    loadAll();
  }

  async function undoTask() {
    try {
      await StudyPilotService.undoTask();
      notify("Undone");
      loadAll();
    } catch (err: any) {
      notify(err.message, "err");
    }
  }

  async function redoTask() {
    try {
      await StudyPilotService.redoTask();
      notify("Redone");
      loadAll();
    } catch (err: any) {
      notify(err.message, "err");
    }
  }

  async function addPrereq(e: React.FormEvent) {
    e.preventDefault();
    try {
      await StudyPilotService.addPrereq(prereq.prereq_code, prereq.course_code);
      setPrereq({ prereq_code: "", course_code: "" });
      notify("Course link added");
      loadAll();
    } catch (err: any) {
      notify(err.message, "err");
    }
  }

  async function removePrereq(p: string, c: string) {
    try {
      await StudyPilotService.removePrereq(p, c);
      notify("Course link removed");
      loadAll();
    } catch (err: any) {
      notify(err.message, "err");
    }
  }

  async function sendAi(e: React.FormEvent) {
    e.preventDefault();
    if (!aiInput.trim()) return;
    const text = aiInput.trim();
    setAiInput("");
    setAiChat((p) => [...p, { role: "user", text }]);
    try {
      const res = await StudyPilotService.aiChat(text);
      setAiChat((p) => [...p, { role: "bot", text: res.reply }]);
    } catch (err: any) {
      setAiChat((p) => [...p, { role: "bot", text: `⚠️ ${err.message}` }]);
    }
  }

  async function runBreakdown(e: React.FormEvent) {
    e.preventDefault();
    if (!bdTitle.trim()) return;
    try {
      const res = await StudyPilotService.taskBreakdown(bdTitle.trim(), bdHours);
      setBdResult(res.subtasks || []);
    } catch (err: any) {
      notify(err.message, "err");
    }
  }

  const upcomingTasks = useMemo(
    () => tasks.filter((t) => t.status === "pending").sort((a, b) => a.deadline.localeCompare(b.deadline)).slice(0, 4),
    [tasks]
  );

  const topTask = useMemo(
    () => tasks.filter((t) => t.status === "pending").sort((a, b) => b.score - a.score)[0] || null,
    [tasks]
  );

  const filteredTasks = tasks.filter((t) => {
    if (taskFilter === "pending" && t.status !== "pending") return false;
    if (taskFilter === "done" && t.status === "pending") return false;
    if (searchQ.trim() && !(t.title + " " + t.course_code).toLowerCase().includes(searchQ.toLowerCase())) return false;
    return true;
  });

  const navItems: { id: NavTab; label: string; icon: any }[] = [
    { id: "dashboard", label: "Home", icon: LayoutDashboard },
    { id: "tasks", label: "My Tasks", icon: ListTodo },
    { id: "courses", label: "Courses", icon: BookOpen },
    { id: "tracker", label: "GPA & Attendance", icon: Award },
    { id: "assistant", label: "Assistant & Notes", icon: Sparkles },
    { id: "updates", label: "Updates", icon: Megaphone },
    ...(user && ["teacher", "dept_admin", "inst_admin", "super_admin"].includes(user.role)
      ? [{ id: "admin" as NavTab, label: "Admin", icon: ShieldCheck }]
      : []),
    { id: "settings", label: "Settings", icon: Settings },
  ];

  // ================= LANDING PAGE =================
  if (!user && view === "landing") {
    return (
      <>
        {themeMode === "cyber" && <CyberRain color={accentColor} />}
        <div className="relative z-10">
          <LandingPage
            onLogin={() => { setAuthMode("login"); setMsg(null); setView("auth"); }}
            onRegister={() => { setAuthMode("register"); setMsg(null); setView("auth"); }}
          />
        </div>
      </>
    );
  }

  // ================= POLISHED LOGIN / REGISTER / FORGOT =================
  if (!user) {
    const inputCls =
      "w-full rounded-xl border border-slate-200 bg-slate-50 px-4 py-2.5 text-sm outline-none transition focus:border-blue-500 focus:bg-white focus:ring-2 focus:ring-blue-500/20 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100 dark:focus:bg-slate-900";

    return (
      <div className="relative flex min-h-screen flex-col items-center justify-center p-4">
        {themeMode === "cyber" && <CyberRain color={accentColor} />}

        <div className="relative z-10 flex w-full max-w-[430px] items-center justify-between mb-4">
          <button
            onClick={() => setView("landing")}
            className="text-sm font-medium opacity-70 transition hover:opacity-100"
          >
            ← Back to Home
          </button>
          <div className="flex items-center gap-1 rounded-xl border border-slate-200/70 bg-white/80 p-1 dark:border-slate-700 dark:bg-slate-900/80">
            {(["light", "dark", "cyber"] as ThemeMode[]).map((m) => (
              <button
                key={m}
                type="button"
                title={`${m} mode`}
                onClick={() => changeTheme(m)}
                className={`rounded-lg p-1.5 transition ${themeMode === m ? "sp-btn-accent" : "opacity-60 hover:opacity-100"}`}
              >
                {m === "light" ? <Sun className="h-3.5 w-3.5" /> : m === "dark" ? <Moon className="h-3.5 w-3.5" /> : <Cpu className="h-3.5 w-3.5" />}
              </button>
            ))}
          </div>
        </div>

        <div className="sp-card relative z-10 w-full max-w-[430px] rounded-3xl p-8">
          <div className="flex flex-col items-center text-center">
            <div className="sp-btn-accent flex h-14 w-14 items-center justify-center rounded-2xl shadow-lg">
              <GraduationCap className="h-7 w-7" />
            </div>
            <h1 className="mt-4 text-2xl font-extrabold tracking-tight">
              {authMode === "login" ? "Welcome back" : authMode === "register" ? "Create your account" : "Reset password"}
            </h1>
            <p className="mt-1 text-sm opacity-65">
              {authMode === "login"
                ? "Sign in to your StudyPilot space"
                : authMode === "register"
                ? "Get started in less than a minute"
                : `Step ${forgotForm.step} of 3`}
            </p>
          </div>

          {authMode !== "forgot" && (
            <>
              {/* Clear Role Selector: Student / Teacher / Admin */}
              <div className="mt-6">
                <p className="mb-2 text-center text-xs font-semibold uppercase tracking-wide opacity-65">
                  {authMode === "login" ? "Sign in as" : "Register as"}
                </p>
                <div className={`grid gap-2 ${authMode === "register" ? "grid-cols-2" : "grid-cols-3"}`}>
                  {(
                    authMode === "register"
                      ? (["student", "teacher"] as const)
                      : (["student", "teacher", "admin"] as const)
                  ).map((r) => {
                    const active = selectedRole === r;
                    return (
                      <button
                        key={r}
                        type="button"
                        onClick={() => { setSelectedRole(r); setMsg(null); }}
                        className={`flex flex-col items-center gap-1 rounded-xl border px-2 py-2.5 text-xs font-semibold capitalize transition ${
                          active
                            ? "sp-btn-accent border-transparent shadow-sm"
                            : "border-slate-200 bg-slate-50 opacity-75 hover:opacity-100 dark:border-slate-700 dark:bg-slate-800/70"
                        }`}
                      >
                        {r === "student" ? (
                          <GraduationCap className="h-4 w-4" />
                        ) : r === "teacher" ? (
                          <BookOpen className="h-4 w-4" />
                        ) : (
                          <ShieldCheck className="h-4 w-4" />
                        )}
                        {r}
                      </button>
                    );
                  })}
                </div>
              </div>

              <div className="mt-4 flex rounded-xl bg-slate-100 p-1 text-sm font-semibold dark:bg-slate-800/80">
                <button
                  type="button"
                  className={`flex-1 rounded-lg py-2 transition ${authMode === "login" ? "sp-btn-accent shadow-sm" : "opacity-70 hover:opacity-100"}`}
                  onClick={() => { setAuthMode("login"); setMsg(null); }}
                >
                  Login
                </button>
                <button
                  type="button"
                  className={`flex-1 rounded-lg py-2 transition ${authMode === "register" ? "sp-btn-accent shadow-sm" : "opacity-70 hover:opacity-100"}`}
                  onClick={() => {
                    setAuthMode("register");
                    if (selectedRole === "admin") setSelectedRole("student");
                    setMsg(null);
                  }}
                >
                  Register
                </button>
              </div>
            </>
          )}

          {authMode !== "forgot" ? (
            <form onSubmit={handleAuth} className="mt-5 space-y-3.5">
              {authMode === "register" && (
                <>
                  <input className={inputCls} placeholder="Full name" value={authForm.name} onChange={(e) => setAuthForm({ ...authForm, name: e.target.value })} required />
                  <input className={inputCls} placeholder="Email address" type="email" value={authForm.email} onChange={(e) => setAuthForm({ ...authForm, email: e.target.value })} required />
                </>
              )}
              <input className={inputCls} placeholder="Username" value={authForm.username} onChange={(e) => setAuthForm({ ...authForm, username: e.target.value })} required />
              <div className="relative">
                <input
                  className={`${inputCls} pr-10`}
                  placeholder="Password"
                  type={showPw ? "text" : "password"}
                  value={authForm.password}
                  onChange={(e) => setAuthForm({ ...authForm, password: e.target.value })}
                  required
                />
                <button
                  type="button"
                  aria-label="Toggle password visibility"
                  onClick={() => setShowPw((s) => !s)}
                  className="absolute right-3 top-2.5 opacity-60 hover:opacity-100"
                >
                  {showPw ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
              {authMode === "login" && (
                <div className="flex justify-end">
                  <button type="button" onClick={() => { setAuthMode("forgot"); setMsg(null); }} className="sp-text-accent text-xs font-semibold hover:underline">
                    Forgot password?
                  </button>
                </div>
              )}
              {msg && (
                <div className={`rounded-xl px-3.5 py-2.5 text-xs font-medium ${msg.kind === "err" ? "bg-rose-500/15 text-rose-500" : "bg-emerald-500/15 text-emerald-500"}`}>
                  {msg.text}
                </div>
              )}
              <button className="sp-btn-accent mt-1 w-full rounded-xl py-3 text-sm font-bold shadow-md">
                {authMode === "login" ? "Sign In →" : "Create Account →"}
              </button>
            </form>
          ) : (
            <form onSubmit={handleForgot} className="mt-5 space-y-3.5">
              {forgotForm.step === 1 && (
                <>
                  <input className={inputCls} placeholder="Username" value={forgotForm.username} onChange={(e) => setForgotForm({ ...forgotForm, username: e.target.value })} required />
                  <input className={inputCls} placeholder="Registered email" type="email" value={forgotForm.email} onChange={(e) => setForgotForm({ ...forgotForm, email: e.target.value })} required />
                </>
              )}
              {forgotForm.step === 2 && (
                <input className={`${inputCls} text-center tracking-[0.4em] font-bold`} placeholder="000000" maxLength={6} value={forgotForm.otp} onChange={(e) => setForgotForm({ ...forgotForm, otp: e.target.value })} required />
              )}
              {forgotForm.step === 3 && (
                <input className={inputCls} placeholder="New password (8+ chars)" type="password" value={forgotForm.newPassword} onChange={(e) => setForgotForm({ ...forgotForm, newPassword: e.target.value })} required />
              )}
              {msg && (
                <div className={`rounded-xl px-3.5 py-2.5 text-xs font-medium ${msg.kind === "err" ? "bg-rose-500/15 text-rose-500" : "bg-emerald-500/15 text-emerald-500"}`}>
                  {msg.text}
                </div>
              )}
              <button className="sp-btn-accent w-full rounded-xl py-3 text-sm font-bold">
                {forgotForm.step === 1 ? "Send Code" : forgotForm.step === 2 ? "Verify Code" : "Save New Password"}
              </button>
              <button type="button" onClick={() => { setAuthMode("login"); setForgotForm((p) => ({ ...p, step: 1 })); }} className="w-full text-center text-xs font-medium opacity-70 hover:opacity-100">
                ← Back to Login
              </button>
            </form>
          )}
        </div>
      </div>
    );
  }

  const doneCount = analytics?.completed_tasks ?? 0;
  const pendingCount = analytics?.pending_tasks ?? 0;
  const overdueCount = analytics?.overdue_tasks ?? 0;
  const activeNavLabel = navItems.find((n) => n.id === tab)?.label ?? "Home";
  const inputCls =
    "rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-sm outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100";

  // ================= CLEAN, INTUITIVE AUTHENTICATED DASHBOARD =================
  return (
    <div className="relative flex min-h-screen">
      {themeMode === "cyber" && <CyberRain color={accentColor} />}

      {/* Left Sidebar */}
      <aside className="sp-sidebar relative z-10 hidden w-60 shrink-0 flex-col text-white lg:flex">
        <div className="flex items-center gap-3 px-5 py-6">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-white/15 ring-1 ring-white/25">
            <GraduationCap className="h-6 w-6 text-white" />
          </div>
          <div>
            <div className="text-[15px] font-bold leading-tight">StudyPilot</div>
            <div className="text-[11px] opacity-70">{themeMode === "cyber" ? "CYBER MODE" : "Student Space"}</div>
          </div>
        </div>

        <nav className="mt-1 flex-1 space-y-1 px-3">
          {navItems.map((item) => {
            const Icon = item.icon;
            const active = tab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setTab(item.id)}
                className={`flex w-full items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition ${
                  active ? "sp-nav-active" : "text-white/80 hover:bg-white/10 hover:text-white"
                }`}
              >
                <Icon className="h-4 w-4" />
                {item.label}
              </button>
            );
          })}
        </nav>

        <div className="border-t border-white/10 p-3">
          <button
            onClick={handleLogout}
            className="flex w-full items-center gap-3 rounded-xl px-3.5 py-2 text-sm text-white/80 hover:bg-white/10 hover:text-white"
          >
            <LogOut className="h-4 w-4" />
            Logout
          </button>
        </div>
      </aside>

      {/* Main Column */}
      <div className="relative z-10 flex min-w-0 flex-1 flex-col">
        {/* Topbar */}
        <header className="sp-card sticky top-0 z-20 flex h-16 items-center justify-between rounded-none border-x-0 border-t-0 px-5 sm:px-6">
          <h1 className="text-lg font-bold">{activeNavLabel}</h1>
          <div className="flex items-center gap-2">
            {/* Quick Theme Switch */}
            <div className="hidden items-center gap-0.5 rounded-xl border border-slate-200/70 bg-slate-50 p-1 dark:border-slate-700 dark:bg-slate-800 sm:flex">
              {(["light", "dark", "cyber"] as ThemeMode[]).map((m) => (
                <button
                  key={m}
                  type="button"
                  title={`${m} theme`}
                  onClick={() => changeTheme(m)}
                  className={`rounded-lg px-2 py-1 text-xs font-semibold capitalize transition ${
                    themeMode === m ? "sp-btn-accent" : "opacity-65 hover:opacity-100"
                  }`}
                >
                  {m === "cyber" ? "Cyber" : m === "dark" ? "Dark" : "Light"}
                </button>
              ))}
            </div>
            <button onClick={undoTask} title="Undo" className="rounded-xl border border-slate-200/70 p-2 opacity-75 hover:opacity-100 dark:border-slate-700">
              <RotateCcw className="h-4 w-4" />
            </button>
            <button onClick={redoTask} title="Redo" className="rounded-xl border border-slate-200/70 p-2 opacity-75 hover:opacity-100 dark:border-slate-700">
              <RotateCw className="h-4 w-4" />
            </button>
            <button onClick={() => setTab("updates")} title="Updates" className="relative rounded-xl border border-slate-200/70 p-2 opacity-75 hover:opacity-100 dark:border-slate-700">
              <Bell className="h-4 w-4" />
              {overdueCount > 0 && <span className="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-rose-500" />}
            </button>
            <div className="relative">
              <button onClick={() => setMenuOpen((o) => !o)} className="flex items-center gap-2 rounded-xl border border-slate-200/70 px-2.5 py-1.5 text-sm font-medium dark:border-slate-700">
                <div className="sp-btn-accent flex h-7 w-7 items-center justify-center rounded-full text-xs font-bold">
                  {(user.name || "S").charAt(0).toUpperCase()}
                </div>
                <span className="hidden sm:inline">{user.name.split(" ")[0]}</span>
                <ChevronDown className="h-3.5 w-3.5 opacity-60" />
              </button>
              {menuOpen && (
                <div className="sp-card absolute right-0 mt-2 w-44 rounded-xl p-1.5 text-sm">
                  <div className="px-3 py-1.5 text-xs opacity-60">@{user.username}</div>
                  <button onClick={() => { setTab("settings"); setMenuOpen(false); }} className="w-full rounded-lg px-3 py-1.5 text-left hover:bg-slate-500/10">Settings</button>
                  <button onClick={handleLogout} className="w-full rounded-lg px-3 py-1.5 text-left text-rose-500 hover:bg-rose-500/10">Logout</button>
                </div>
              )}
            </div>
          </div>
        </header>

        {/* Mobile Nav */}
        <div className="sp-card flex gap-1.5 overflow-x-auto rounded-none border-x-0 px-4 py-2 lg:hidden">
          {navItems.map((item) => (
            <button key={item.id} onClick={() => setTab(item.id)} className={`whitespace-nowrap rounded-lg px-3 py-1.5 text-xs font-semibold ${tab === item.id ? "sp-btn-accent" : "opacity-70"}`}>
              {item.label}
            </button>
          ))}
        </div>

        {/* Toast */}
        {msg && (
          <div className="px-6 pt-4">
            <div className={`rounded-xl border px-4 py-2.5 text-sm font-medium ${msg.kind === "err" ? "border-rose-500/30 bg-rose-500/10 text-rose-500" : "border-emerald-500/30 bg-emerald-500/10 text-emerald-600 dark:text-emerald-400"}`}>
              {msg.text}
            </div>
          </div>
        )}

        <main className="mx-auto w-full max-w-6xl flex-1 p-5 sm:p-6">
          <ErrorBoundary>
          <Breadcrumbs items={["StudyPilot", activeNavLabel]} />
          {/* ================= 1. HOME (SIMPLE & CLEAR) ================= */}
          {tab === "dashboard" && (
            <div className="space-y-6 sp-fade-up">
              {/* Hero Greeting + Top Priority Action */}
              <div className="sp-card flex flex-col justify-between gap-4 rounded-2xl p-6 md:flex-row md:items-center">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wide opacity-60">Welcome back</p>
                  <h2 className="mt-1 text-2xl font-bold">{user.name}</h2>
                  <p className="mt-1 text-sm opacity-75">
                    {topTask
                      ? <>Focus next on <b>{topTask.title}</b> ({topTask.course_code}) — due {topTask.deadline}.</>
                      : "You are all caught up! Add a new task whenever you are ready."}
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <button onClick={() => setTab("tasks")} className="sp-btn-accent inline-flex items-center gap-1.5 rounded-xl px-4 py-2.5 text-sm font-semibold">
                    <Plus className="h-4 w-4" /> Add Task
                  </button>
                  <button onClick={() => setTab("courses")} className="rounded-xl border border-slate-200/80 px-4 py-2.5 text-sm font-semibold hover:bg-slate-500/10 dark:border-slate-700">
                    Manage Courses
                  </button>
                </div>
              </div>

              {/* 4 Clean KPI Cards */}
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                {[
                  { label: "Courses", val: courses.length, icon: BookOpen, go: "courses" as NavTab },
                  { label: "Completed", val: doneCount, icon: CheckCircle2, go: "tasks" as NavTab },
                  { label: "Health Score", val: `${analytics?.health_score ?? 100}%`, icon: TrendingUp, go: "dashboard" as NavTab },
                  { label: "Hours (Next 3d)", val: `${analytics?.hours_next_3d ?? 0}h`, icon: Clock, go: "tasks" as NavTab },
                ].map((k) => {
                  const Icon = k.icon;
                  return (
                    <button key={k.label} onClick={() => setTab(k.go)} className="sp-card rounded-2xl p-5 text-left transition hover:-translate-y-0.5">
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-medium opacity-70">{k.label}</span>
                        <div className="sp-bg-accent-soft sp-text-accent flex h-9 w-9 items-center justify-center rounded-xl">
                          <Icon className="h-4 w-4" />
                        </div>
                      </div>
                      <div className="mt-2 text-2xl font-bold">{k.val}</div>
                    </button>
                  );
                })}
              </div>

              {/* Clean Smooth Line Chart & Donut Chart (Live & Interactive) */}
              <div className="grid gap-6 lg:grid-cols-2">
                <div className="sp-card rounded-2xl p-6">
                  <div className="mb-2 flex items-center justify-between">
                    <h3 className="text-base font-bold">Weekly Progress</h3>
                    <span className="sp-bg-accent-soft sp-text-accent rounded-full px-2.5 py-0.5 text-[11px] font-semibold">
                      Live
                    </span>
                  </div>
                  <WeeklyAreaChart
                    tasks={tasks}
                    accent={accentColor}
                    onSelectDate={(dateStr) => {
                      const match = tasks.find((t) => t.deadline === dateStr && t.status === "pending");
                      setTaskFilter("pending");
                      setSearchQ(match ? match.title : "");
                      setTab("tasks");
                    }}
                  />
                </div>
                <div className="sp-card rounded-2xl p-6">
                  <div className="mb-2 flex items-center justify-between">
                    <h3 className="text-base font-bold">My Task Status</h3>
                    <span className="text-[11px] opacity-55">Click slice to filter</span>
                  </div>
                  <DonutChart
                    done={doneCount}
                    pending={pendingCount}
                    overdue={overdueCount}
                    onSelect={(filter) => {
                      setTaskFilter(filter);
                      setSearchQ("");
                      setTab("tasks");
                    }}
                  />
                </div>
              </div>

              {/* Clean Upcoming Deadlines */}
              <div className="sp-card rounded-2xl p-6">
                <div className="mb-4 flex items-center justify-between">
                  <h3 className="text-base font-bold">Upcoming Deadlines</h3>
                  <button onClick={() => setTab("tasks")} className="sp-text-accent text-xs font-semibold hover:underline">View all →</button>
                </div>
                <div className="space-y-2.5">
                  {upcomingTasks.length === 0 ? (
                    <p className="text-sm opacity-65">No pending deadlines right now.</p>
                  ) : (
                    upcomingTasks.map((t) => (
                      <div key={t.id} className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200/60 px-4 py-3 dark:border-slate-800">
                        <div className="flex items-center gap-3">
                          <Calendar className="sp-text-accent h-4 w-4" />
                          <div>
                            <div className="text-sm font-semibold">{t.title}</div>
                            <div className="text-xs opacity-60">{t.course_code} · Due {t.deadline} · {t.remaining_hours}h left</div>
                          </div>
                        </div>
                        <button onClick={() => completeTask(t.id)} className="rounded-lg bg-emerald-500/15 px-3 py-1 text-xs font-semibold text-emerald-600 hover:bg-emerald-500/25 dark:text-emerald-400">
                          Mark Done
                        </button>
                      </div>
                    ))
                  )}
                </div>
              </div>
            </div>
          )}

          {/* ================= 2. MY TASKS (SIMPLE, CLEAN & ACTIONABLE) ================= */}
          {tab === "tasks" && (
            <div className="space-y-5 sp-fade-up">
              <form onSubmit={addTask} className="sp-card grid gap-3 rounded-2xl p-5 md:grid-cols-6">
                <select className={inputCls} value={newTask.course_code} onChange={(e) => setNewTask({ ...newTask, course_code: e.target.value })} required>
                  <option value="">Course</option>
                  {courses.map((c) => <option key={c.id} value={c.code}>{c.code}</option>)}
                </select>
                <input className={`${inputCls} md:col-span-2`} placeholder="What do you need to finish?" value={newTask.title} onChange={(e) => setNewTask({ ...newTask, title: e.target.value })} required />
                <input className={inputCls} type="date" value={newTask.deadline} onChange={(e) => setNewTask({ ...newTask, deadline: e.target.value })} required />
                <input className={inputCls} type="number" step="0.5" min="0.5" placeholder="Hours" value={newTask.estimated_hours} onChange={(e) => setNewTask({ ...newTask, estimated_hours: parseFloat(e.target.value) })} required />
                <button className="sp-btn-accent inline-flex items-center justify-center gap-1.5 rounded-xl px-4 py-2 text-sm font-semibold">
                  <Plus className="h-4 w-4" /> Add
                </button>
              </form>

              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-2">
                  <div className="sp-card flex rounded-xl p-1 text-xs font-semibold">
                    {(["pending", "all", "done"] as const).map((f) => (
                      <button key={f} onClick={() => setTaskFilter(f)} className={`rounded-lg px-3 py-1.5 capitalize ${taskFilter === f ? "sp-btn-accent" : "opacity-70"}`}>
                        {f}
                      </button>
                    ))}
                  </div>
                  <div className="relative">
                    <Search className="absolute left-3 top-2.5 h-4 w-4 opacity-50" />
                    <input className={`${inputCls} pl-9`} placeholder="Search…" value={searchQ} onChange={(e) => setSearchQ(e.target.value)} />
                  </div>
                </div>
                <select className={inputCls} value={profile} onChange={(e) => { setProfile(e.target.value); loadAll(e.target.value); }}>
                  <option value="classic">Sort: Balanced Urgency</option>
                  <option value="deadline_rush">Sort: Earliest Deadline</option>
                  <option value="workload_balance">Sort: Workload Balance</option>
                  <option value="exam_prep">Sort: Exam Focus</option>
                </select>
              </div>

              <div className="sp-card overflow-x-auto rounded-2xl">
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-slate-200/70 text-xs uppercase tracking-wide opacity-60 dark:border-slate-800">
                    <tr>
                      <th className="p-4">Task</th>
                      <th className="p-4">Course</th>
                      <th className="p-4">Due</th>
                      <th className="p-4">Hours Left</th>
                      <th className="p-4">Priority</th>
                      <th className="p-4 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200/50 dark:divide-slate-800">
                    {filteredTasks.length === 0 ? (
                      <tr><td colSpan={6} className="p-8 text-center text-sm opacity-60">No tasks match this view.</td></tr>
                    ) : (
                      filteredTasks.map((t) => (
                        <tr key={t.id} className={t.status !== "pending" ? "opacity-55" : ""}>
                          <td className="p-4 font-semibold">{t.title}</td>
                          <td className="p-4"><span className="sp-bg-accent-soft sp-text-accent rounded-md px-2 py-0.5 text-xs font-semibold">{t.course_code}</span></td>
                          <td className="p-4 text-xs">{t.deadline}</td>
                          <td className="p-4 text-xs">{t.remaining_hours}h / {t.estimated_hours}h</td>
                          <td className="p-4">
                            <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${t.status !== "pending" ? "bg-emerald-500/15 text-emerald-500" : t.overdue_risk_pct >= 70 ? "bg-rose-500/15 text-rose-500" : t.overdue_risk_pct >= 40 ? "bg-amber-500/15 text-amber-500" : "bg-blue-500/15 text-blue-500"}`}>
                              {t.status !== "pending" ? "Done" : `${t.score}`}
                            </span>
                          </td>
                          <td className="space-x-1.5 p-4 text-right">
                            {t.status === "pending" && (
                              <>
                                <button onClick={() => completeTask(t.id)} title="Done" className="rounded-lg bg-emerald-500/15 p-1.5 text-emerald-500 hover:bg-emerald-500/25"><CheckCircle2 className="h-4 w-4" /></button>
                                <button onClick={() => setEditingTask(t)} title="Edit" className="rounded-lg bg-blue-500/15 p-1.5 text-blue-500 hover:bg-blue-500/25"><Pencil className="h-4 w-4" /></button>
                              </>
                            )}
                            <button onClick={() => deleteTask(t.id)} title="Delete" className="rounded-lg bg-rose-500/15 p-1.5 text-rose-500 hover:bg-rose-500/25"><Trash2 className="h-4 w-4" /></button>
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>

              {editingTask && (
                <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-sm">
                  <form onSubmit={saveEditTask} className="sp-card w-full max-w-md space-y-3.5 rounded-2xl p-6">
                    <h3 className="text-lg font-bold">Edit Task</h3>
                    <input className={`${inputCls} w-full`} value={editingTask.title} onChange={(e) => setEditingTask({ ...editingTask, title: e.target.value })} required />
                    <input className={`${inputCls} w-full`} type="date" value={editingTask.deadline} onChange={(e) => setEditingTask({ ...editingTask, deadline: e.target.value })} required />
                    <div className="grid grid-cols-2 gap-3">
                      <div>
                        <label className="text-xs opacity-70">Total hours</label>
                        <input className={`${inputCls} mt-1 w-full`} type="number" step="0.5" value={editingTask.estimated_hours} onChange={(e) => setEditingTask({ ...editingTask, estimated_hours: parseFloat(e.target.value) })} />
                      </div>
                      <div>
                        <label className="text-xs opacity-70">Remaining hours</label>
                        <input className={`${inputCls} mt-1 w-full`} type="number" step="0.5" value={editingTask.remaining_hours} onChange={(e) => setEditingTask({ ...editingTask, remaining_hours: parseFloat(e.target.value) })} />
                      </div>
                    </div>
                    <div className="flex justify-end gap-2 pt-2">
                      <button type="button" onClick={() => setEditingTask(null)} className="rounded-xl border border-slate-300/60 px-4 py-2 text-sm dark:border-slate-700">Cancel</button>
                      <button className="sp-btn-accent rounded-xl px-4 py-2 text-sm font-semibold">Save</button>
                    </div>
                  </form>
                </div>
              )}
            </div>
          )}

          {/* ================= 3. COURSES + SIMPLE ORDER ================= */}
          {tab === "courses" && (
            <div className="space-y-6 sp-fade-up">
              <form onSubmit={addCourse} className="sp-card grid gap-3 rounded-2xl p-5 md:grid-cols-4">
                <input className={inputCls} placeholder="Code (e.g. CS101)" value={newCourse.code} onChange={(e) => setNewCourse({ ...newCourse, code: e.target.value })} required />
                <input className={inputCls} placeholder="Course Name" value={newCourse.name} onChange={(e) => setNewCourse({ ...newCourse, name: e.target.value })} required />
                <input className={inputCls} type="number" min="1" max="6" value={newCourse.credits} onChange={(e) => setNewCourse({ ...newCourse, credits: parseInt(e.target.value, 10) })} required />
                <button className="sp-btn-accent rounded-xl px-4 py-2 text-sm font-semibold">+ Add Course</button>
              </form>

              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {courses.map((c) => (
                  <div key={c.id} className="sp-card flex items-start justify-between rounded-2xl p-5">
                    <div>
                      <span className="sp-bg-accent-soft sp-text-accent rounded-md px-2 py-0.5 text-xs font-bold">{c.code}</span>
                      <h3 className="mt-2 font-bold">{c.name}</h3>
                      <p className="mt-1 text-xs opacity-65">{c.credits} credit hours</p>
                    </div>
                    <button onClick={() => deleteCourse(c.id)} className="rounded-lg bg-rose-500/15 p-1.5 text-rose-500 hover:bg-rose-500/25"><Trash2 className="h-4 w-4" /></button>
                  </div>
                ))}
              </div>

              <div className="sp-card rounded-2xl p-6 space-y-4">
                <div>
                  <h3 className="text-base font-bold">Course Order (Optional)</h3>
                  <p className="text-xs opacity-65">Link courses that should be finished before another.</p>
                </div>
                <form onSubmit={addPrereq} className="flex flex-wrap gap-2">
                  <input className={inputCls} placeholder="Finish first (e.g. CS101)" value={prereq.prereq_code} onChange={(e) => setPrereq({ ...prereq, prereq_code: e.target.value })} required />
                  <input className={inputCls} placeholder="Then take (e.g. CS201)" value={prereq.course_code} onChange={(e) => setPrereq({ ...prereq, course_code: e.target.value })} required />
                  <button className="sp-btn-accent rounded-xl px-4 py-2 text-sm font-semibold">Link</button>
                </form>
                <div className="text-xs opacity-80">
                  <b>Suggested order:</b> {(graph?.topological_order || []).join(" → ") || "Add courses to see order"}
                </div>
                {(graph?.edges || []).length > 0 && (
                  <div className="space-y-2">
                    {graph.edges.map((e: any, i: number) => (
                      <div key={i} className="flex items-center justify-between rounded-xl border border-slate-200/60 px-4 py-2 text-sm dark:border-slate-800">
                        <span><b>{e.prereq}</b> → <b>{e.course}</b></span>
                        <button onClick={() => removePrereq(e.prereq, e.course)} className="text-xs font-semibold text-rose-500 hover:underline">Remove</button>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          )}

          {/* ================= 4. ASSISTANT & NOTES ================= */}
          {tab === "assistant" && (
            <div className="space-y-6 sp-fade-up">
              <div className="grid gap-6 xl:grid-cols-2">
                <div className="sp-card flex flex-col rounded-2xl p-6">
                  <h2 className="mb-3 flex items-center gap-2 text-base font-bold"><Sparkles className="sp-text-accent h-4 w-4" /> Study Assistant</h2>
                  <div className="mb-3 h-72 space-y-2.5 overflow-y-auto rounded-xl bg-slate-500/5 p-3 text-sm">
                    {aiChat.map((m, i) => (
                      <div key={i} className={`rounded-xl px-3.5 py-2 ${m.role === "user" ? "sp-btn-accent ml-10" : "mr-10 border border-slate-200/60 bg-white/80 dark:border-slate-700 dark:bg-slate-800/80"}`}>
                        {m.text}
                      </div>
                    ))}
                  </div>
                  <form onSubmit={sendAi} className="flex gap-2">
                    <input className={`${inputCls} flex-1`} placeholder="Ask anything about your studies…" value={aiInput} onChange={(e) => setAiInput(e.target.value)} />
                    <button className="sp-btn-accent rounded-xl px-4 py-2 text-sm font-semibold">Send</button>
                  </form>
                </div>

                <div className="sp-card rounded-2xl p-6">
                  <h2 className="text-base font-bold">Project Splitter</h2>
                  <p className="mb-4 text-xs opacity-65">Turn a big assignment into smaller, easy study blocks.</p>
                  <form onSubmit={runBreakdown} className="mb-4 flex flex-wrap gap-2">
                    <input className={`${inputCls} flex-1`} placeholder="e.g. Final Project" value={bdTitle} onChange={(e) => setBdTitle(e.target.value)} required />
                    <input className={`${inputCls} w-20`} type="number" step="0.5" min="1" value={bdHours} onChange={(e) => setBdHours(parseFloat(e.target.value))} />
                    <button className="sp-btn-accent rounded-xl px-4 py-2 text-sm font-semibold">Split</button>
                  </form>
                  <div className="space-y-2">
                    {bdResult.map((s) => (
                      <div key={s.step} className="flex items-center justify-between rounded-xl border border-slate-200/60 px-3.5 py-2.5 text-sm dark:border-slate-800">
                        <span><b>{s.step}.</b> {s.title}</span>
                        <span className="sp-bg-accent-soft sp-text-accent rounded-full px-2.5 py-0.5 text-xs font-semibold">{s.estimated_hours}h</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              <div className="sp-card rounded-2xl p-6">
                <h2 className="mb-1 text-base font-bold">My Study Notes</h2>
                <p className="mb-4 text-xs opacity-65">Your saved notes help the assistant give better answers.</p>
                <form
                  onSubmit={async (e) => {
                    e.preventDefault();
                    try {
                      await StudyPilotService.createNote(newNote);
                      setNewNote({ course_code: "GENERAL", title: "", content: "" });
                      notify("Note saved");
                      loadAll();
                    } catch (err: any) {
                      notify(err.message, "err");
                    }
                  }}
                  className="mb-4 grid gap-2 md:grid-cols-4"
                >
                  <input className={inputCls} placeholder="Course" value={newNote.course_code} onChange={(e) => setNewNote({ ...newNote, course_code: e.target.value })} />
                  <input className={inputCls} placeholder="Note title" value={newNote.title} onChange={(e) => setNewNote({ ...newNote, title: e.target.value })} required />
                  <input className={inputCls} placeholder="Key points…" value={newNote.content} onChange={(e) => setNewNote({ ...newNote, content: e.target.value })} required />
                  <button className="sp-btn-accent rounded-xl px-4 py-2 text-sm font-semibold">Save Note</button>
                </form>
                <div className="grid gap-3 md:grid-cols-2">
                  {notes.map((n) => (
                    <div key={n.id} className="flex items-start justify-between gap-3 rounded-xl border border-slate-200/60 p-4 text-sm dark:border-slate-800">
                      <div>
                        <span className="sp-bg-accent-soft sp-text-accent rounded px-2 py-0.5 text-xs font-semibold">{n.course_code}</span>{" "}
                        <b>{n.title}</b>
                        <p className="mt-1 text-xs opacity-70">{n.content}</p>
                      </div>
                      <button onClick={async () => { await StudyPilotService.deleteNote(n.id); notify("Note deleted"); loadAll(); }} className="rounded-lg bg-rose-500/15 p-1.5 text-rose-500"><Trash2 className="h-4 w-4" /></button>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* ================= 5. UPDATES ================= */}
          {tab === "updates" && (
            <div className="sp-card space-y-5 rounded-2xl p-6 sp-fade-up">
              <h2 className="text-lg font-bold">Announcements &amp; Updates</h2>
              <form
                onSubmit={async (e) => {
                  e.preventDefault();
                  try {
                    await StudyPilotService.createAnnouncement(newAnn);
                    setNewAnn({ title: "", body: "" });
                    notify("Posted");
                    loadAll();
                  } catch (err: any) {
                    notify(err.message, "err");
                  }
                }}
                className="space-y-3 rounded-xl border border-slate-200/60 p-4 dark:border-slate-800"
              >
                <input className={`${inputCls} w-full`} placeholder="Title" value={newAnn.title} onChange={(e) => setNewAnn({ ...newAnn, title: e.target.value })} required />
                <textarea className={`${inputCls} w-full`} rows={2} placeholder="Write a message or update…" value={newAnn.body} onChange={(e) => setNewAnn({ ...newAnn, body: e.target.value })} required />
                <button className="sp-btn-accent rounded-xl px-4 py-2 text-sm font-semibold">Post Update</button>
              </form>
              <div className="space-y-3">
                {announcements.length === 0 ? (
                  <p className="text-sm opacity-65">No updates yet.</p>
                ) : (
                  announcements.map((a) => (
                    <div key={a.id} className="rounded-xl border border-slate-200/60 p-4 dark:border-slate-800">
                      <div className="flex items-center justify-between">
                        <b>{a.title}</b>
                        <span className="text-xs opacity-50">{String(a.created_at).slice(0, 16)}</span>
                      </div>
                      <p className="mt-1 text-sm opacity-75">{a.body}</p>
                    </div>
                  ))
                )}
              </div>
            </div>
          )}

          {/* ================= GPA, ATTENDANCE, SKILLS & GROUPS ================= */}
          {tab === "tracker" && (
            <div className="space-y-6">
              <IntelligencePanel />
              <AcademicToolsView courses={courses} tasks={tasks} inputCls={inputCls} />
            </div>
          )}

          {/* ================= 6. ADMIN ================= */}
          {tab === "admin" && (
            <div className="space-y-6">
              <AdminTeacherConsole
                userRole={user.role}
                instStats={instStats}
                instUsers={instUsers}
                departments={departments}
                auditLogs={auditLogs}
                inputCls={inputCls}
                onRefresh={() => loadAll()}
                notify={notify}
              />
              {["teacher", "dept_admin", "inst_admin", "super_admin"].includes(user.role) && (
                <SupportQueuePanel />
              )}
            </div>
          )}

          {/* ================= 7. SETTINGS (LIGHT / DARK / CYBER + CUSTOM COLOR) ================= */}
          {tab === "settings" && (
            <div className="grid gap-6 lg:grid-cols-2 sp-fade-up">
              <div className="sp-card space-y-6 rounded-2xl p-6">
                <div>
                  <h2 className="flex items-center gap-2 text-lg font-bold"><Palette className="sp-text-accent h-5 w-5" /> Theme &amp; Colors</h2>
                  <p className="mt-1 text-xs opacity-65">Pick Light, Dark, or Cyber (with soft falling rain). Pick any color to customize the sidebar and buttons.</p>
                </div>

                {/* Theme Mode Cards */}
                <div className="grid grid-cols-3 gap-3">
                  <button
                    type="button"
                    onClick={() => changeTheme("light")}
                    className={`flex flex-col items-center gap-2 rounded-2xl border p-4 text-sm font-semibold transition ${
                      themeMode === "light" ? "border-blue-500 ring-2 ring-blue-500/30 bg-blue-500/10" : "border-slate-200/70 dark:border-slate-700 hover:bg-slate-500/5"
                    }`}
                  >
                    <Sun className="h-5 w-5 text-amber-500" />
                    Light
                  </button>
                  <button
                    type="button"
                    onClick={() => changeTheme("dark")}
                    className={`flex flex-col items-center gap-2 rounded-2xl border p-4 text-sm font-semibold transition ${
                      themeMode === "dark" ? "border-blue-500 ring-2 ring-blue-500/30 bg-blue-500/10" : "border-slate-200/70 dark:border-slate-700 hover:bg-slate-500/5"
                    }`}
                  >
                    <Moon className="h-5 w-5 text-indigo-400" />
                    Dark
                  </button>
                  <button
                    type="button"
                    onClick={() => changeTheme("cyber")}
                    className={`flex flex-col items-center gap-2 rounded-2xl border p-4 text-sm font-semibold transition ${
                      themeMode === "cyber" ? "border-emerald-400 ring-2 ring-emerald-400/40 bg-emerald-500/15 text-emerald-300" : "border-slate-200/70 dark:border-slate-700 hover:bg-slate-500/5"
                    }`}
                  >
                    <Cpu className="h-5 w-5 text-emerald-400" />
                    Cyber
                  </button>
                </div>

                {/* Custom Color Picker */}
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-semibold">Custom Accent Color</span>
                    <label className="flex cursor-pointer items-center gap-2 text-xs font-mono">
                      <input
                        type="color"
                        value={accentColor}
                        onChange={(e) => changeAccent(e.target.value)}
                        className="h-7 w-10 cursor-pointer rounded border-0 bg-transparent p-0"
                      />
                      {accentColor}
                    </label>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {COLOR_PRESETS.map((p) => (
                      <button
                        key={p.value}
                        type="button"
                        title={p.name}
                        onClick={() => changeAccent(p.value)}
                        style={{ background: p.value }}
                        className={`h-8 w-8 rounded-full border-2 transition hover:scale-110 ${
                          accentColor.toLowerCase() === p.value.toLowerCase() ? "border-white ring-2 ring-slate-400 scale-110" : "border-transparent"
                        }`}
                      />
                    ))}
                  </div>
                </div>
              </div>

              <div className="sp-card space-y-3 rounded-2xl p-6">
                <h2 className="text-lg font-bold">Account Details</h2>
                <div className="space-y-2 text-sm">
                  <div className="flex justify-between border-b border-slate-200/50 pb-2 dark:border-slate-800"><span className="opacity-65">Name</span><b>{user.name}</b></div>
                  <div className="flex justify-between border-b border-slate-200/50 pb-2 dark:border-slate-800"><span className="opacity-65">Username</span><b>@{user.username}</b></div>
                  <div className="flex justify-between border-b border-slate-200/50 pb-2 dark:border-slate-800"><span className="opacity-65">Email</span><b>{user.email || "—"}</b></div>
                  <div className="flex justify-between border-b border-slate-200/50 pb-2 dark:border-slate-800"><span className="opacity-65">Role</span><span className="sp-bg-accent-soft sp-text-accent rounded-full px-2.5 py-0.5 text-xs font-semibold capitalize">{user.role}</span></div>
                  <div className="flex justify-between"><span className="opacity-65">Active Theme</span><b className="capitalize">{themeMode} Mode</b></div>
                </div>
              </div>
            </div>
          )}
          </ErrorBoundary>
        </main>
      </div>
    </div>
  );
}
