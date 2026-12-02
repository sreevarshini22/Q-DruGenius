import React from "react";
import { AlertCircle, AlertTriangle, CheckCircle2, Info, Loader2, ShieldAlert } from "lucide-react";

export const PageHeader: React.FC<{
  title: string;
  subtitle: string;
  actions?: React.ReactNode;
}> = ({ title, subtitle, actions }) => (
  <div className="mb-6 flex flex-col gap-3 border-b border-slate-200 pb-4 dark:border-slate-800 sm:flex-row sm:items-center sm:justify-between">
    <div>
      <h1 className="text-xl font-semibold tracking-tight text-slate-900 dark:text-slate-100 sm:text-2xl">
        {title}
      </h1>
      <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">{subtitle}</p>
    </div>
    {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
  </div>
);

export const StatCard: React.FC<{
  label: string;
  value: string | number;
  hint?: string;
  accent?: "blue" | "cyan" | "emerald" | "slate";
  icon?: React.ReactNode;
}> = ({ label, value, hint, accent = "blue", icon }) => {
  const accentClasses = {
    blue: "border-t-electric-600 dark:border-t-electric-400",
    cyan: "border-t-qcyan-600 dark:border-t-qcyan-400",
    emerald: "border-t-emerald-600 dark:border-t-emerald-400",
    slate: "border-t-slate-500",
  }[accent];

  return (
    <div
      className={`rounded-xl border border-slate-200 border-t-4 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900 ${accentClasses}`}
    >
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium uppercase tracking-wider text-slate-500 dark:text-slate-400">
          {label}
        </span>
        {icon && <span className="text-slate-400 dark:text-slate-500">{icon}</span>}
      </div>
      <div className="mt-2 font-mono text-2xl font-semibold text-slate-900 dark:text-slate-100">
        {value}
      </div>
      {hint && <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">{hint}</p>}
    </div>
  );
};

export const StatusBadge: React.FC<{
  status: string;
}> = ({ status }) => {
  const normalized = status.toLowerCase();
  if (normalized === "ready" || normalized === "valid" || normalized === "ok" || normalized === "completed") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-medium text-emerald-700 ring-1 ring-inset ring-emerald-600/20 dark:bg-emerald-950/60 dark:text-emerald-300">
        <CheckCircle2 className="h-3.5 w-3.5" />
        {status}
      </span>
    );
  }
  if (normalized === "positive (1)") {
    return (
      <span className="inline-flex items-center rounded-full bg-electric-500/10 px-2.5 py-0.5 text-xs font-medium text-electric-600 ring-1 ring-inset ring-electric-600/20 dark:text-electric-400">
        Positive (1)
      </span>
    );
  }
  if (normalized === "negative (0)") {
    return (
      <span className="inline-flex items-center rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-700 ring-1 ring-inset ring-slate-300 dark:bg-slate-800 dark:text-slate-300 dark:ring-slate-700">
        Negative (0)
      </span>
    );
  }
  if (normalized === "degraded" || normalized.includes("invalid")) {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2.5 py-0.5 text-xs font-medium text-amber-800 ring-1 ring-inset ring-amber-600/20 dark:bg-amber-950/60 dark:text-amber-300">
        <AlertTriangle className="h-3.5 w-3.5" />
        {status}
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 rounded-full bg-rose-50 px-2.5 py-0.5 text-xs font-medium text-rose-700 ring-1 ring-inset ring-rose-600/20 dark:bg-rose-950/60 dark:text-rose-300">
      <AlertCircle className="h-3.5 w-3.5" />
      {status}
    </span>
  );
};

export const LoadingBanner: React.FC<{ message: string }> = ({ message }) => (
  <div className="flex items-center gap-3 rounded-xl border border-electric-500/25 bg-electric-500/5 px-4 py-3 text-sm text-electric-600 dark:text-electric-400">
    <Loader2 className="h-4 w-4 animate-spin shrink-0" />
    <span>{message}</span>
  </div>
);

export const ErrorAlert: React.FC<{ message: string; onRetry?: () => void }> = ({ message, onRetry }) => (
  <div
    role="alert"
    className="flex flex-col gap-2 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800 dark:border-rose-900/60 dark:bg-rose-950/40 dark:text-rose-200 sm:flex-row sm:items-center sm:justify-between"
  >
    <div className="flex items-start gap-2.5">
      <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600 dark:text-rose-400" />
      <span>{message}</span>
    </div>
    {onRetry && (
      <button
        type="button"
        onClick={onRetry}
        className="self-start rounded-lg bg-rose-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-rose-700"
      >
        Retry
      </button>
    )}
  </div>
);

export const EmptyState: React.FC<{
  title: string;
  description: string;
  action?: React.ReactNode;
  icon?: React.ReactNode;
}> = ({ title, description, action, icon }) => (
  <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-slate-300 bg-white px-6 py-12 text-center dark:border-slate-700 dark:bg-slate-900/60">
    <div className="mb-3 rounded-full bg-slate-100 p-3 text-electric-600 dark:bg-slate-800 dark:text-qcyan-400">
      {icon ?? <Info className="h-6 w-6" />}
    </div>
    <h3 className="text-base font-semibold text-slate-900 dark:text-slate-100">{title}</h3>
    <p className="mt-1 max-w-md text-sm text-slate-600 dark:text-slate-400">{description}</p>
    {action && <div className="mt-4">{action}</div>}
  </div>
);

export const DisclaimerBanner: React.FC<{ text?: string }> = ({ text }) => (
  <div className="mt-6 flex items-start gap-3 rounded-xl border border-qcyan-500/30 bg-qcyan-500/5 px-4 py-3 text-xs leading-relaxed text-slate-700 dark:border-qcyan-500/20 dark:bg-qcyan-950/30 dark:text-slate-300">
    <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-qcyan-600 dark:text-qcyan-400" />
    <div>
      <span className="font-semibold text-slate-900 dark:text-slate-100">
        Scientific Responsibility Notice:{" "}
      </span>
      {text ||
        "Q-DruGenius is a computational research-support platform, not a medical diagnostic system. These predictions are computational research estimates requiring experimental validation and must not be used to claim that a molecule is safe or suitable for human use."}
    </div>
  </div>
);

export const MoleculeStructureViewer: React.FC<{
  svg: string | null;
  imageBase64: string | null;
  caption?: string;
}> = ({ svg, imageBase64, caption }) => (
  <div className="flex flex-col items-center justify-center rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
    {svg ? (
      <div
        className="rdkit-svg-frame flex w-full items-center justify-center rounded-lg bg-white p-2"
        dangerouslySetInnerHTML={{ __html: svg }}
      />
    ) : imageBase64 ? (
      <img
        src={imageBase64}
        alt={caption || "2D molecular structure"}
        className="max-h-64 rounded-lg bg-white object-contain p-2"
      />
    ) : (
      <div className="py-12 text-xs text-slate-500">2D structure depiction unavailable</div>
    )}
    {caption && (
      <p className="mt-2 truncate max-w-full font-mono text-xs text-slate-500 dark:text-slate-400">
        {caption}
      </p>
    )}
  </div>
);
