import * as React from "react";

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "ghost" | "outline";
  size?: "sm" | "md" | "lg";
}

export function Button({
  variant = "primary",
  size = "md",
  className = "",
  ...props
}: ButtonProps) {
  const base =
    "inline-flex items-center justify-center gap-2 rounded-xl font-semibold transition focus:outline-none focus:ring-2 focus:ring-blue-500/40 disabled:pointer-events-none disabled:opacity-50";
  const variants: Record<NonNullable<ButtonProps["variant"]>, string> = {
    primary:
      "bg-[#0b3f7e] text-white shadow-sm hover:bg-[#1d65c1] dark:bg-blue-600 dark:hover:bg-blue-500",
    secondary:
      "bg-blue-50 text-[#0b3f7e] hover:bg-blue-100 dark:bg-slate-800 dark:text-blue-200 dark:hover:bg-slate-700",
    outline:
      "border border-slate-200 bg-white text-slate-700 hover:border-blue-300 hover:text-[#0b3f7e] dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:border-blue-500",
    ghost:
      "text-slate-600 hover:bg-slate-100 hover:text-[#0b3f7e] dark:text-slate-300 dark:hover:bg-slate-800 dark:hover:text-white",
  };
  const sizes: Record<NonNullable<ButtonProps["size"]>, string> = {
    sm: "px-3 py-1.5 text-xs",
    md: "px-4 py-2 text-sm",
    lg: "px-6 py-3 text-sm",
  };
  return (
    <button
      className={`${base} ${variants[variant]} ${sizes[size]} ${className}`}
      {...props}
    />
  );
}

export function Badge({
  children,
  tone = "navy",
  className = "",
}: {
  children: React.ReactNode;
  tone?: "navy" | "green" | "amber" | "purple" | "slate";
  className?: string;
}) {
  const tones: Record<string, string> = {
    navy: "border-blue-200 bg-blue-50 text-[#0b3f7e] dark:border-blue-900/70 dark:bg-blue-950/60 dark:text-blue-300",
    green: "border-emerald-200 bg-emerald-50 text-emerald-700 dark:border-emerald-900/70 dark:bg-emerald-950/60 dark:text-emerald-300",
    amber: "border-amber-200 bg-amber-50 text-amber-800 dark:border-amber-900/70 dark:bg-amber-950/60 dark:text-amber-300",
    purple: "border-purple-200 bg-purple-50 text-purple-700 dark:border-purple-900/70 dark:bg-purple-950/60 dark:text-purple-300",
    slate: "border-slate-200 bg-slate-100 text-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300",
  };
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold ${tones[tone]} ${className}`}
    >
      {children}
    </span>
  );
}
