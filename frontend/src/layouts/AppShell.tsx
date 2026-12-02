import React, { useEffect, useState } from "react";
import { NavLink, useLocation, useNavigate } from "react-router-dom";
import {
  Activity,
  Atom,
  BarChart3,
  ChevronRight,
  Database,
  FlaskConical,
  GitCompareArrows,
  Home,
  Layers,
  Menu,
  Moon,
  PlusCircle,
  Sun,
  X,
} from "lucide-react";
import { useTheme } from "../context/ThemeContext";
import { fetchHealth } from "../services/api";
import { DisclaimerBanner } from "../components/UiPrimitives";
import { ToastContainer } from "../components/ToastContainer";

interface NavItem {
  to: string;
  label: string;
  icon: React.ReactNode;
  group: "Workspace" | "Intelligence & Data" | "Operations";
}

const NAV_ITEMS: NavItem[] = [
  { to: "/", label: "Dashboard", icon: <Home className="h-4 w-4" />, group: "Workspace" },
  { to: "/explorer", label: "Molecule Explorer", icon: <Atom className="h-4 w-4" />, group: "Workspace" },
  { to: "/predict", label: "ADMET Prediction", icon: <FlaskConical className="h-4 w-4" />, group: "Workspace" },
  { to: "/screening", label: "Virtual Screening", icon: <Layers className="h-4 w-4" />, group: "Workspace" },
  { to: "/models", label: "Model Comparison", icon: <GitCompareArrows className="h-4 w-4" />, group: "Intelligence & Data" },
  { to: "/analytics", label: "Research Analytics", icon: <BarChart3 className="h-4 w-4" />, group: "Intelligence & Data" },
  { to: "/history", label: "Prediction History", icon: <Database className="h-4 w-4" />, group: "Intelligence & Data" },
  { to: "/status", label: "System Status", icon: <Activity className="h-4 w-4" />, group: "Operations" },
];

const ROUTE_TITLES: Record<string, string> = {
  "/": "Home & Research Dashboard",
  "/explorer": "Molecule Explorer",
  "/predict": "ADMET Prediction Workspace",
  "/screening": "Virtual Screening Workspace",
  "/models": "Model Intelligence & Comparison",
  "/analytics": "Research Analytics",
  "/history": "Prediction History",
  "/status": "System Status",
};

export const AppShell: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [backendLive, setBackendLive] = useState<boolean | null>(null);
  const { darkMode, toggleDarkMode } = useTheme();
  const location = useLocation();
  const navigate = useNavigate();

  useEffect(() => {
    let active = true;
    fetchHealth()
      .then((res) => {
        if (active) setBackendLive(res.models_loaded);
      })
      .catch(() => {
        if (active) setBackendLive(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const currentTitle = ROUTE_TITLES[location.pathname] || "Workspace";

  const groups: Array<NavItem["group"]> = ["Workspace", "Intelligence & Data", "Operations"];

  const renderNavLinks = () => (
    <nav className="flex-1 space-y-5 px-3 py-4" aria-label="Main Navigation">
      {groups.map((group) => (
        <div key={group}>
          <div className="mb-1.5 px-3 text-[11px] font-semibold uppercase tracking-wider text-blue-200/70">
            {group}
          </div>
          <div className="space-y-1">
            {NAV_ITEMS.filter((item) => item.group === group).map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === "/"}
                onClick={() => setSidebarOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
                    isActive
                      ? "bg-electric-600 text-white shadow-sm ring-1 ring-qcyan-400/40"
                      : "text-slate-200 hover:bg-white/10 hover:text-white"
                  }`
                }
              >
                {item.icon}
                <span>{item.label}</span>
              </NavLink>
            ))}
          </div>
        </div>
      ))}
    </nav>
  );

  return (
    <div className="flex min-h-screen bg-slate-50 dark:bg-slate-950">
      {/* Desktop Sidebar */}
      <aside className="hidden w-64 shrink-0 flex-col bg-navy-950 text-white lg:flex">
        <div className="flex items-center gap-2.5 border-b border-white/10 px-5 py-4">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-gradient-to-br from-electric-500 to-qcyan-500 text-white shadow">
            <FlaskConical className="h-5 w-5" />
          </div>
          <div>
            <div className="text-base font-bold tracking-tight">Q-DruGenius</div>
            <div className="text-[11px] text-qcyan-400">Quantum ADMET Platform</div>
          </div>
        </div>
        {renderNavLinks()}
        <div className="border-t border-white/10 px-4 py-3 text-xs text-slate-300">
          <div className="flex items-center justify-between">
            <span>Tasks / Qubits</span>
            <span className="font-mono text-qcyan-400">22 / 8q-2L</span>
          </div>
          <div className="mt-1 text-[11px] text-slate-400">
            CPU Simulation (PennyLane default.qubit)
          </div>
        </div>
      </aside>

      {/* Mobile Drawer Sidebar */}
      {sidebarOpen && (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          <div
            className="fixed inset-0 bg-slate-950/60"
            onClick={() => setSidebarOpen(false)}
            aria-hidden="true"
          />
          <aside className="relative z-50 flex w-64 flex-col bg-navy-950 text-white shadow-xl">
            <div className="flex items-center justify-between border-b border-white/10 px-4 py-3.5">
              <span className="text-base font-bold">Q-DruGenius</span>
              <button
                type="button"
                onClick={() => setSidebarOpen(false)}
                aria-label="Close navigation menu"
                className="rounded p-1 hover:bg-white/10"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            {renderNavLinks()}
          </aside>
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Top Bar */}
        <header className="sticky top-0 z-30 flex h-14 items-center justify-between border-b border-slate-200 bg-white/95 px-4 backdrop-blur dark:border-slate-800 dark:bg-slate-900/95 sm:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open navigation menu"
              className="rounded-lg p-1.5 text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800 lg:hidden"
            >
              <Menu className="h-5 w-5" />
            </button>
            <nav aria-label="Breadcrumb" className="flex items-center gap-1.5 text-xs sm:text-sm">
              <span className="font-medium text-slate-500 dark:text-slate-400">Q-DruGenius</span>
              <ChevronRight className="h-3.5 w-3.5 text-slate-400" />
              <span className="font-semibold text-slate-900 dark:text-slate-100">{currentTitle}</span>
            </nav>
          </div>

          <div className="flex items-center gap-2.5">
            <span
              className={`hidden items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium sm:inline-flex ${
                backendLive === true
                  ? "bg-emerald-50 text-emerald-700 ring-1 ring-emerald-600/20 dark:bg-emerald-950/60 dark:text-emerald-300"
                  : backendLive === false
                  ? "bg-amber-50 text-amber-800 ring-1 ring-amber-600/20 dark:bg-amber-950/60 dark:text-amber-300"
                  : "bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300"
              }`}
            >
              <span
                className={`h-1.5 w-1.5 rounded-full ${
                  backendLive === true
                    ? "bg-emerald-500"
                    : backendLive === false
                    ? "bg-amber-500"
                    : "bg-slate-400"
                }`}
              />
              {backendLive === true
                ? "CPU Models Ready"
                : backendLive === false
                ? "Backend Offline"
                : "Checking API..."}
            </span>

            <button
              type="button"
              onClick={() => navigate("/predict")}
              className="inline-flex items-center gap-1.5 rounded-lg bg-electric-600 px-3 py-1.5 text-xs font-medium text-white shadow-sm hover:bg-electric-500"
            >
              <PlusCircle className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">Predict Molecule</span>
            </button>

            <button
              type="button"
              onClick={toggleDarkMode}
              aria-label="Toggle color theme"
              className="rounded-lg border border-slate-200 p-1.5 text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
            >
              {darkMode ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
          </div>
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8">
          {children}
          <DisclaimerBanner />
        </main>
      </div>
      <ToastContainer />
    </div>
  );
};
