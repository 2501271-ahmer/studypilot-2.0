"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  ArrowRight,
  BarChart3,
  BookOpen,
  CalendarClock,
  CheckCircle2,
  ChevronDown,
  GraduationCap,
  Lightbulb,
  Menu,
  Moon,
  Sparkles,
  Sun,
  X,
} from "lucide-react";
import { Button } from "./ui/primitives";

interface LandingPageProps {
  onLogin: () => void;
  onRegister: () => void;
}

const FEATURES = [
  {
    icon: CalendarClock,
    title: "Smart Task Priority",
    desc: "Every task is ranked by how soon it is due, how long it takes, and how hard it is — so you always start with what matters most.",
    bg: "bg-[#edf4ff] dark:bg-blue-950/50",
    color: "text-[#0b3f7e] dark:text-blue-300",
  },
  {
    icon: BookOpen,
    title: "Course Organizer",
    desc: "Keep your semester subjects, assignments, deadlines, and notes neatly organized inside one calm, easy-to-browse workspace.",
    bg: "bg-[#ecfdf3] dark:bg-emerald-950/50",
    color: "text-emerald-700 dark:text-emerald-300",
  },
  {
    icon: BarChart3,
    title: "Progress Tracking",
    desc: "Follow your weekly momentum, completed tasks, and remaining study hours with clean visuals that keep you motivated.",
    bg: "bg-[#f4efff] dark:bg-purple-950/50",
    color: "text-purple-700 dark:text-purple-300",
  },
  {
    icon: Lightbulb,
    title: "Early Deadline Alerts",
    desc: "Spot busy weeks and tasks at risk of being late well before the deadline, giving you time to adjust your schedule calmly.",
    bg: "bg-[#fff7e6] dark:bg-amber-950/50",
    color: "text-amber-700 dark:text-amber-300",
  },
  {
    icon: Sparkles,
    title: "Friendly Study Assistant",
    desc: "Break big projects into smaller study steps and ask questions using your own saved course notes whenever you get stuck.",
    bg: "bg-[#eef2ff] dark:bg-indigo-950/50",
    color: "text-indigo-700 dark:text-indigo-300",
  },
  {
    icon: GraduationCap,
    title: "Clear Study Order",
    desc: "Connect courses that build on each other so you always know what to finish first before moving on to the next topic.",
    bg: "bg-[#f0fdfa] dark:bg-teal-950/50",
    color: "text-teal-700 dark:text-teal-300",
  },
];

const SAMPLE_TASKS = [
  { task: "Calculus Quiz Prep", course: "MA110", due: "Tomorrow", score: 92, status: "High Priority", tone: "bg-rose-100 text-rose-700 dark:bg-rose-950/60 dark:text-rose-300" },
  { task: "Lab Report Draft", course: "CS101", due: "In 3 days", score: 76, status: "Due Soon", tone: "bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300" },
  { task: "Reading Summary", course: "ENG102", due: "In 6 days", score: 48, status: "On Track", tone: "bg-blue-100 text-[#0b3f7e] dark:bg-blue-950/60 dark:text-blue-300" },
  { task: "Group Slides", course: "BUS201", due: "Completed", score: 100, status: "Done", tone: "bg-emerald-100 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300" },
];

const SAMPLE_COURSES = [
  { course: "Calculus", code: "MA110", credits: 3, done: "6 / 7", status: "Active" },
  { course: "Intro to Computing", code: "CS101", credits: 3, done: "5 / 6", status: "Active" },
  { course: "English Composition", code: "ENG102", credits: 2, done: "4 / 4", status: "On Track" },
  { course: "Business Basics", code: "BUS201", credits: 3, done: "3 / 4", status: "Active" },
];

const STEPS = [
  { num: "1", title: "Add your courses", desc: "Enter your semester subjects with credits and difficulty in just a few clicks." },
  { num: "2", title: "List your tasks", desc: "Add assignments, quizzes, and due dates — StudyPilot ranks them automatically." },
  { num: "3", title: "Follow your plan", desc: "Work through the top task first, track your progress, and finish ahead of schedule." },
];

const FAQS = [
  {
    q: "Who is StudyPilot for?",
    a: "StudyPilot is made for students who want one simple, peaceful place to manage courses, deadlines, notes, and daily study plans.",
  },
  {
    q: "Is it easy to get started?",
    a: "Yes. Create your free account, add your courses, and your smart priority board is ready in less than a minute.",
  },
  {
    q: "Can it help me plan big projects?",
    a: "Yes. The Study Assistant breaks large assignments into manageable steps so big deadlines feel much easier to tackle.",
  },
  {
    q: "Does it work on phones and laptops?",
    a: "Yes. The layout adapts smoothly to mobile, tablet, and desktop screens, with both light and dark modes.",
  },
];

function SimpleChart() {
  return (
    <svg viewBox="0 0 360 120" className="w-full" aria-hidden="true">
      <defs>
        <linearGradient id="spSimpleArea" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#1d65c1" stopOpacity="0.25" />
          <stop offset="100%" stopColor="#1d65c1" stopOpacity="0.02" />
        </linearGradient>
      </defs>
      <path
        d="M 24 88 L 88 70 L 152 50 L 216 62 L 280 38 L 336 24 L 336 102 L 24 102 Z"
        fill="url(#spSimpleArea)"
      />
      <path
        d="M 24 88 L 88 70 L 152 50 L 216 62 L 280 38 L 336 24"
        fill="none"
        stroke="#1d65c1"
        strokeWidth="2.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      {[
        [24, 88, "Mon"],
        [88, 70, "Tue"],
        [152, 50, "Wed"],
        [216, 62, "Thu"],
        [280, 38, "Fri"],
        [336, 24, "Sat"],
      ].map(([x, y, day]) => (
        <g key={String(day)}>
          <circle cx={Number(x)} cy={Number(y)} r="4" fill="#1d65c1" stroke="#fff" strokeWidth="1.8" />
          <text x={Number(x)} y="116" textAnchor="middle" fontSize="10" fill="currentColor" fillOpacity="0.55">
            {day}
          </text>
        </g>
      ))}
    </svg>
  );
}

export default function LandingPage({ onLogin, onRegister }: LandingPageProps) {
  const [dark, setDark] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [openFaq, setOpenFaq] = useState<number | null>(0);
  const [portalView, setPortalView] = useState<"student" | "teacher" | "admin">("student");

  // Cinema-door intro curtain state
  const [curtainPhase, setCurtainPhase] = useState<"closed" | "opening" | "gone">("closed");

  const openDoors = useCallback(() => {
    setCurtainPhase((prev) => {
      if (prev !== "closed") return prev;
      setTimeout(() => setCurtainPhase("gone"), 1000);
      return "opening";
    });
  }, []);

  useEffect(() => {
    const saved = localStorage.getItem("sp_theme");
    const isDark = saved === "dark";
    setDark(isDark);
    document.documentElement.classList.toggle("dark", isDark);
  }, []);

  useEffect(() => {
    if (curtainPhase !== "closed") return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        openDoors();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [curtainPhase, openDoors]);

  function toggleTheme() {
    const next = !dark;
    setDark(next);
    document.documentElement.classList.toggle("dark", next);
    localStorage.setItem("sp_theme", next ? "dark" : "light");
  }

  return (
    <div className="min-h-screen bg-[#f4f7fb] text-slate-800 transition-colors dark:bg-[#070d1a] dark:text-slate-100">
      {/* ================= CINEMA DOOR INTRO CURTAIN ================= */}
      {curtainPhase !== "gone" && (
        <div
          className={`fixed inset-0 z-50 flex items-center justify-center ${
            curtainPhase === "opening" ? "pointer-events-none" : ""
          }`}
          role="dialog"
          aria-modal="true"
          aria-label="Welcome to StudyPilot"
        >
          {/* Left Cinema Door */}
          <div
            className={`sp-door absolute inset-y-0 left-0 w-1/2 border-r border-white/10 bg-gradient-to-br from-[#051f40] via-[#0b3f7e] to-[#062853] ${
              curtainPhase === "opening" ? "-translate-x-full" : "translate-x-0"
            }`}
          />
          {/* Right Cinema Door */}
          <div
            className={`sp-door absolute inset-y-0 right-0 w-1/2 border-l border-white/10 bg-gradient-to-bl from-[#051f40] via-[#0b3f7e] to-[#062853] ${
              curtainPhase === "opening" ? "translate-x-full" : "translate-x-0"
            }`}
          />

          {/* Center Flying-In Greeting */}
          <div
            className={`relative z-10 flex flex-col items-center px-6 text-center text-white transition-all duration-500 ${
              curtainPhase === "opening" ? "scale-110 opacity-0" : "opacity-100"
            }`}
          >
            <div className="sp-fly-in flex flex-col items-center">
              <div className="flex h-20 w-20 items-center justify-center rounded-3xl bg-white/15 shadow-2xl ring-1 ring-white/30 backdrop-blur">
                <GraduationCap className="h-11 w-11 text-white" />
              </div>
              <p className="mt-6 text-xs font-semibold uppercase tracking-[0.28em] text-blue-200">
                Welcome to
              </p>
              <h1 className="mt-2 text-5xl font-extrabold tracking-tight sm:text-6xl">
                Your <span className="text-blue-200">StudyPilot</span>
              </h1>
              <p className="mt-3 max-w-md text-sm text-blue-100/90 sm:text-base">
                Your calm, smart space to organize courses, prioritize deadlines, and finish every semester strong.
              </p>
            </div>

            <button
              type="button"
              onClick={openDoors}
              autoFocus
              className="sp-pulse-soft mt-10 inline-flex items-center gap-2.5 rounded-full border border-white/35 bg-white/15 px-8 py-3.5 text-sm font-semibold text-white shadow-lg backdrop-blur transition hover:scale-105 hover:bg-white hover:text-[#0b3f7e] focus:outline-none focus:ring-2 focus:ring-white/60"
            >
              <span>Press</span>
              <kbd className="rounded-md border border-current/40 bg-white/15 px-2 py-0.5 text-xs font-bold">
                Enter
              </kbd>
              <span>to Continue</span>
              <ArrowRight className="h-4 w-4" />
            </button>
          </div>
        </div>
      )}

      {/* Navbar */}
      <header className="sticky top-0 z-40 border-b border-slate-200/80 bg-white/90 backdrop-blur dark:border-slate-800 dark:bg-[#0b1224]/90">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
          <a href="#top" className="flex items-center gap-2.5 focus:outline-none">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#0b3f7e] text-white shadow-sm">
              <GraduationCap className="h-5 w-5" />
            </div>
            <span className="text-lg font-bold tracking-tight text-slate-900 dark:text-white">
              Study<span className="text-[#1d65c1] dark:text-blue-400">Pilot</span>
            </span>
          </a>

          <nav className="hidden items-center gap-7 text-sm font-medium text-slate-600 dark:text-slate-300 md:flex" aria-label="Main navigation">
            <a href="#features" className="transition hover:text-[#0b3f7e] dark:hover:text-blue-300">Features</a>
            <a href="#tables" className="transition hover:text-[#0b3f7e] dark:hover:text-blue-300">Overview</a>
            <a href="#how" className="transition hover:text-[#0b3f7e] dark:hover:text-blue-300">How it works</a>
            <a href="#faq" className="transition hover:text-[#0b3f7e] dark:hover:text-blue-300">FAQ</a>
          </nav>

          <div className="hidden items-center gap-2 md:flex">
            <button
              type="button"
              onClick={toggleTheme}
              aria-label={dark ? "Switch to light mode" : "Switch to dark mode"}
              className="rounded-xl border border-slate-200 bg-white p-2 text-slate-600 transition hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 dark:hover:bg-slate-800"
            >
              {dark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
            <Button variant="ghost" size="sm" onClick={onLogin}>
              Login
            </Button>
            <Button variant="primary" size="sm" onClick={onRegister}>
              Get Started
            </Button>
          </div>

          <div className="flex items-center gap-2 md:hidden">
            <button
              type="button"
              onClick={toggleTheme}
              aria-label={dark ? "Switch to light mode" : "Switch to dark mode"}
              className="rounded-xl border border-slate-200 bg-white p-2 text-slate-600 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300"
            >
              {dark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
            <button
              type="button"
              onClick={() => setMobileOpen((o) => !o)}
              aria-expanded={mobileOpen}
              aria-label="Toggle menu"
              className="rounded-xl border border-slate-200 bg-white p-2 text-slate-700 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
            >
              {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
          </div>
        </div>

        {mobileOpen && (
          <div className="border-t border-slate-200 bg-white px-4 py-4 dark:border-slate-800 dark:bg-[#0b1224] md:hidden">
            <nav className="flex flex-col gap-2 text-sm font-medium">
              <a href="#features" onClick={() => setMobileOpen(false)} className="rounded-lg px-2 py-2 hover:bg-slate-100 dark:hover:bg-slate-800">Features</a>
              <a href="#tables" onClick={() => setMobileOpen(false)} className="rounded-lg px-2 py-2 hover:bg-slate-100 dark:hover:bg-slate-800">Overview</a>
              <a href="#how" onClick={() => setMobileOpen(false)} className="rounded-lg px-2 py-2 hover:bg-slate-100 dark:hover:bg-slate-800">How it works</a>
              <a href="#faq" onClick={() => setMobileOpen(false)} className="rounded-lg px-2 py-2 hover:bg-slate-100 dark:hover:bg-slate-800">FAQ</a>
              <div className="mt-2 flex gap-2 border-t border-slate-100 pt-3 dark:border-slate-800">
                <Button variant="outline" size="sm" className="flex-1" onClick={onLogin}>Login</Button>
                <Button variant="primary" size="sm" className="flex-1" onClick={onRegister}>Get Started</Button>
              </div>
            </nav>
          </div>
        )}
      </header>

      <main id="top">
        {/* Hero Section */}
        <section className="relative overflow-hidden">
          <div className="pointer-events-none absolute -right-24 -top-24 h-80 w-80 rounded-full bg-blue-200/35 blur-3xl dark:bg-blue-900/20" />
          <div className="pointer-events-none absolute -left-24 bottom-0 h-72 w-72 rounded-full bg-indigo-200/30 blur-3xl dark:bg-indigo-900/20" />

          <div className="relative mx-auto grid max-w-6xl items-center gap-12 px-4 py-14 sm:px-6 md:py-20 lg:grid-cols-2">
            <div>
              <div className="inline-flex items-center gap-2 rounded-full border border-blue-200 bg-blue-50 px-3.5 py-1 text-xs font-semibold text-[#0b3f7e] dark:border-blue-900/60 dark:bg-blue-950/60 dark:text-blue-300">
                <Sparkles className="h-3.5 w-3.5" />
                Your Smart Study Companion
              </div>
              <h1 className="mt-5 text-4xl font-extrabold leading-[1.12] tracking-tight text-slate-900 dark:text-white sm:text-5xl">
                Plan Smarter.{" "}
                <span className="text-[#0b3f7e] dark:text-blue-400">Stress Less.</span>{" "}
                Score Better.
              </h1>
              <p className="mt-4 max-w-lg text-base leading-relaxed text-slate-600 dark:text-slate-300">
                StudyPilot brings your courses, deadlines, notes, and daily priorities together in one calm place — so you stop guessing what to study next and start finishing with confidence.
              </p>
              <div className="mt-8 flex flex-wrap items-center gap-3">
                <Button size="lg" onClick={onRegister}>
                  Get Started <ArrowRight className="h-4 w-4" />
                </Button>
                <a href="#features">
                  <Button variant="outline" size="lg">
                    Explore Features
                  </Button>
                </a>
              </div>
            </div>

            {/* Clean Sample Dashboard Preview */}
            <div>
              <div className="sp-card overflow-hidden rounded-3xl">
                <div className="sp-sidebar flex items-center justify-between px-5 py-3 text-white">
                  <span className="flex items-center gap-2 text-xs font-semibold">
                    <GraduationCap className="h-4 w-4" /> StudyPilot Dashboard
                  </span>
                  <span className="rounded-full bg-white/15 px-2.5 py-0.5 text-[10px]">Sample Preview</span>
                </div>
                <div className="space-y-4 p-5">
                  <div className="grid grid-cols-3 gap-3">
                    <div className="rounded-2xl border border-blue-100 bg-[#edf4ff] p-3.5 dark:border-blue-900/40 dark:bg-blue-950/30">
                      <div className="text-[11px] text-slate-600 dark:text-slate-400">Courses</div>
                      <div className="mt-0.5 text-xl font-bold text-slate-900 dark:text-white">6</div>
                    </div>
                    <div className="rounded-2xl border border-emerald-100 bg-[#ecfdf3] p-3.5 dark:border-emerald-900/40 dark:bg-emerald-950/30">
                      <div className="text-[11px] text-slate-600 dark:text-slate-400">Done</div>
                      <div className="mt-0.5 text-xl font-bold text-slate-900 dark:text-white">84%</div>
                    </div>
                    <div className="rounded-2xl border border-amber-100 bg-[#fff7e6] p-3.5 dark:border-amber-900/40 dark:bg-amber-950/30">
                      <div className="text-[11px] text-slate-600 dark:text-slate-400">Due Soon</div>
                      <div className="mt-0.5 text-xl font-bold text-slate-900 dark:text-white">2</div>
                    </div>
                  </div>
                  <div className="rounded-2xl border border-slate-100 bg-slate-50/80 p-3.5 text-slate-700 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300">
                    <SimpleChart />
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* Features Grid */}
        <section id="features" className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
              Everything you need to study with clarity
            </h2>
            <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">
              Thoughtful tools built around how students actually plan their week, manage courses, and prepare for exams.
            </p>
          </div>
          <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {FEATURES.map((f) => {
              const Icon = f.icon;
              return (
                <div key={f.title} className="sp-card rounded-2xl p-6 transition hover:-translate-y-0.5 hover:shadow-md">
                  <div className={`flex h-11 w-11 items-center justify-center rounded-xl ${f.bg} ${f.color}`}>
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="mt-4 text-base font-bold text-slate-900 dark:text-white">{f.title}</h3>
                  <p className="mt-1.5 text-sm leading-relaxed text-slate-600 dark:text-slate-300">{f.desc}</p>
                </div>
              );
            })}
          </div>
        </section>

        {/* Beautiful Overview Tables (Restored!) */}
        <section id="tables" className="border-y border-slate-200/70 bg-white/70 py-16 dark:border-slate-800/70 dark:bg-slate-950/40">
          <div className="mx-auto max-w-6xl px-4 sm:px-6">
            <div className="mx-auto max-w-2xl text-center">
              <h2 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
                See your entire semester at a glance
              </h2>
              <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">
                Clean tables keep your priorities, deadlines, and course progress crystal clear — sample view below.
              </p>
            </div>

            <div className="mt-10 grid gap-6 lg:grid-cols-2">
              {/* Smart Priority Board Table */}
              <div className="sp-card overflow-hidden rounded-2xl">
                <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4 dark:border-slate-800">
                  <div>
                    <h3 className="text-base font-bold text-slate-900 dark:text-white">Priority Board</h3>
                    <p className="text-xs text-slate-500 dark:text-slate-400">Tasks sorted by urgency &amp; effort</p>
                  </div>
                  <span className="rounded-full bg-blue-50 px-2.5 py-1 text-[11px] font-semibold text-[#0b3f7e] dark:bg-blue-950/60 dark:text-blue-300">
                    Sample
                  </span>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:bg-slate-900 dark:text-slate-400">
                      <tr>
                        <th className="px-5 py-3">Task</th>
                        <th className="px-4 py-3">Due</th>
                        <th className="px-4 py-3">Score</th>
                        <th className="px-4 py-3">Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                      {SAMPLE_TASKS.map((row) => (
                        <tr key={row.task} className="hover:bg-blue-50/40 dark:hover:bg-slate-800/50">
                          <td className="px-5 py-3.5">
                            <div className="font-semibold text-slate-800 dark:text-slate-100">{row.task}</div>
                            <div className="text-xs text-slate-400">{row.course}</div>
                          </td>
                          <td className="px-4 py-3.5 text-xs text-slate-600 dark:text-slate-300">{row.due}</td>
                          <td className="px-4 py-3.5">
                            <div className="flex items-center gap-2">
                              <div className="h-1.5 w-14 rounded-full bg-slate-100 dark:bg-slate-800">
                                <div className="h-1.5 rounded-full bg-[#1d65c1]" style={{ width: `${row.score}%` }} />
                              </div>
                              <span className="text-xs font-semibold text-slate-700 dark:text-slate-200">{row.score}</span>
                            </div>
                          </td>
                          <td className="px-4 py-3.5">
                            <span className={`whitespace-nowrap rounded-full px-2.5 py-1 text-[11px] font-semibold ${row.tone}`}>
                              {row.status}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Semester Course Summary Table */}
              <div className="sp-card overflow-hidden rounded-2xl">
                <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4 dark:border-slate-800">
                  <div>
                    <h3 className="text-base font-bold text-slate-900 dark:text-white">Course Progress</h3>
                    <p className="text-xs text-slate-500 dark:text-slate-400">Credits and completion per subject</p>
                  </div>
                  <span className="rounded-full bg-emerald-50 px-2.5 py-1 text-[11px] font-semibold text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300">
                    Sample
                  </span>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:bg-slate-900 dark:text-slate-400">
                      <tr>
                        <th className="px-5 py-3">Course</th>
                        <th className="px-4 py-3">Credits</th>
                        <th className="px-4 py-3">Tasks</th>
                        <th className="px-4 py-3">Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                      {SAMPLE_COURSES.map((row) => (
                        <tr key={row.code} className="hover:bg-blue-50/40 dark:hover:bg-slate-800/50">
                          <td className="px-5 py-3.5">
                            <div className="font-semibold text-slate-800 dark:text-slate-100">{row.course}</div>
                            <div className="text-xs text-slate-400">{row.code}</div>
                          </td>
                          <td className="px-4 py-3.5 text-xs font-medium text-slate-600 dark:text-slate-300">{row.credits} hrs</td>
                          <td className="px-4 py-3.5 text-xs font-semibold text-slate-700 dark:text-slate-200">{row.done}</td>
                          <td className="px-4 py-3.5">
                            <span className="rounded-full bg-emerald-100 px-2.5 py-1 text-[11px] font-semibold text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300">
                              {row.status}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* How it works */}
        <section id="how" className="mx-auto max-w-5xl px-4 py-16 sm:px-6">
          <h2 className="text-center text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
            Ready in 3 simple steps
          </h2>
          <p className="mx-auto mt-2 max-w-md text-center text-sm text-slate-600 dark:text-slate-300">
            No complicated setup — just add your subjects and let StudyPilot organize the rest.
          </p>
          <div className="mt-10 grid gap-6 md:grid-cols-3">
            {STEPS.map((s) => (
              <div key={s.num} className="sp-card rounded-2xl p-6 text-center">
                <div className="mx-auto flex h-10 w-10 items-center justify-center rounded-full bg-[#0b3f7e] text-sm font-bold text-white">
                  {s.num}
                </div>
                <h3 className="mt-4 text-base font-bold text-slate-900 dark:text-white">{s.title}</h3>
                <p className="mt-1.5 text-sm leading-relaxed text-slate-600 dark:text-slate-300">{s.desc}</p>
              </div>
            ))}
          </div>
        </section>

        {/* Role Preview */}
        <section id="preview" className="mx-auto max-w-5xl px-4 pb-16 sm:px-6">
          <div className="text-center">
            <h2 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
              One workspace for everyone
            </h2>
            <div className="mt-6 inline-flex rounded-xl border border-slate-200 bg-white p-1 text-sm font-medium shadow-sm dark:border-slate-700 dark:bg-slate-900" role="tablist">
              {(["student", "teacher", "admin"] as const).map((r) => (
                <button
                  key={r}
                  type="button"
                  role="tab"
                  aria-selected={portalView === r}
                  onClick={() => setPortalView(r)}
                  className={`rounded-lg px-4 py-2 capitalize transition ${
                    portalView === r ? "bg-[#0b3f7e] text-white" : "text-slate-600 hover:text-[#0b3f7e] dark:text-slate-300"
                  }`}
                >
                  {r}
                </button>
              ))}
            </div>
          </div>
          <div className="sp-card mt-7 rounded-3xl p-8 text-center">
            {portalView === "student" && (
              <>
                <h3 className="text-lg font-bold text-slate-900 dark:text-white">For Students</h3>
                <p className="mx-auto mt-2 max-w-lg text-sm leading-relaxed text-slate-600 dark:text-slate-300">
                  Keep track of every course, focus on your highest-priority assignment first, and stay calm through quizzes, projects, and finals.
                </p>
              </>
            )}
            {portalView === "teacher" && (
              <>
                <h3 className="text-lg font-bold text-slate-900 dark:text-white">
                  For Teachers <span className="ml-2 rounded-full bg-amber-50 px-2.5 py-0.5 text-[11px] font-semibold text-amber-700">Coming Soon</span>
                </h3>
                <p className="mx-auto mt-2 max-w-lg text-sm leading-relaxed text-slate-600 dark:text-slate-300">
                  Share class updates, follow course progress, and support students who fall behind before exams arrive.
                </p>
              </>
            )}
            {portalView === "admin" && (
              <>
                <h3 className="text-lg font-bold text-slate-900 dark:text-white">
                  For Institutions <span className="ml-2 rounded-full bg-purple-50 px-2.5 py-0.5 text-[11px] font-semibold text-purple-700">Preview</span>
                </h3>
                <p className="mx-auto mt-2 max-w-lg text-sm leading-relaxed text-slate-600 dark:text-slate-300">
                  Manage users, post campus announcements, and view overall progress from one simple dashboard.
                </p>
              </>
            )}
            <div className="mt-5 flex flex-wrap justify-center gap-6 text-xs font-medium text-slate-500 dark:text-slate-400">
              <span className="flex items-center gap-1.5"><CheckCircle2 className="h-4 w-4 text-emerald-500" /> Easy to use</span>
              <span className="flex items-center gap-1.5"><CheckCircle2 className="h-4 w-4 text-emerald-500" /> Clean tables</span>
              <span className="flex items-center gap-1.5"><CheckCircle2 className="h-4 w-4 text-emerald-500" /> Light &amp; Dark mode</span>
            </div>
          </div>
        </section>

        {/* FAQ */}
        <section id="faq" className="mx-auto max-w-3xl px-4 pb-16 sm:px-6">
          <h2 className="text-center text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
            Common Questions
          </h2>
          <div className="mt-8 space-y-3">
            {FAQS.map((item, i) => {
              const isOpen = openFaq === i;
              return (
                <div key={item.q} className="sp-card overflow-hidden rounded-2xl">
                  <button
                    type="button"
                    aria-expanded={isOpen}
                    onClick={() => setOpenFaq(isOpen ? null : i)}
                    className="flex w-full items-center justify-between gap-4 px-5 py-4 text-left text-sm font-semibold text-slate-900 dark:text-white"
                  >
                    <span>{item.q}</span>
                    <ChevronDown className={`h-4 w-4 shrink-0 text-slate-400 transition ${isOpen ? "rotate-180" : ""}`} />
                  </button>
                  {isOpen && (
                    <div className="border-t border-slate-100 px-5 py-3.5 text-sm leading-relaxed text-slate-600 dark:border-slate-800 dark:text-slate-300">
                      {item.a}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </section>

        {/* Final CTA */}
        <section className="mx-auto max-w-5xl px-4 pb-16 sm:px-6">
          <div className="sp-sidebar rounded-3xl px-8 py-12 text-center text-white shadow-xl shadow-blue-950/15">
            <h2 className="text-2xl font-bold sm:text-3xl">Ready for a calmer semester?</h2>
            <p className="mx-auto mt-2 max-w-md text-sm text-blue-100">
              Start organizing your courses and tasks in less than a minute.
            </p>
            <div className="mt-7 flex flex-wrap justify-center gap-3">
              <button
                type="button"
                onClick={onRegister}
                className="rounded-xl bg-white px-6 py-3 text-sm font-bold text-[#0b3f7e] transition hover:bg-blue-50"
              >
                Create Free Account →
              </button>
              <button
                type="button"
                onClick={onLogin}
                className="rounded-xl border border-white/30 bg-white/10 px-6 py-3 text-sm font-semibold text-white transition hover:bg-white/20"
              >
                Login
              </button>
            </div>
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-200 bg-white py-6 dark:border-slate-800 dark:bg-[#0b1224]">
        <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-3 px-4 text-xs text-slate-500 dark:text-slate-400 sm:flex-row sm:px-6">
          <div className="flex items-center gap-2 font-semibold text-slate-700 dark:text-slate-200">
            <GraduationCap className="h-4 w-4 text-[#0b3f7e] dark:text-blue-400" />
            StudyPilot
          </div>
          <div className="flex items-center gap-4">
            <button
              type="button"
              onClick={() => setCurtainPhase("closed")}
              className="font-medium text-[#1d65c1] hover:underline dark:text-blue-400"
            >
              Replay Intro
            </button>
            <span>© StudyPilot · Your Smart Study Companion</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
