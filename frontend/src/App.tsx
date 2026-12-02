import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { ThemeProvider } from "./context/ThemeContext";
import { ToastProvider } from "./context/ToastContext";
import { AppShell } from "./layouts/AppShell";
import { AnalyticsPage } from "./pages/AnalyticsPage";
import { DashboardPage } from "./pages/DashboardPage";
import { HistoryPage } from "./pages/HistoryPage";
import { ModelComparisonPage } from "./pages/ModelComparisonPage";
import { MoleculeExplorerPage } from "./pages/MoleculeExplorerPage";
import { PredictionPage } from "./pages/PredictionPage";
import { ScreeningPage } from "./pages/ScreeningPage";
import { SystemStatusPage } from "./pages/SystemStatusPage";

export const AppRoutes: React.FC = () => (
  <AppShell>
    <Routes>
      <Route path="/" element={<DashboardPage />} />
      <Route path="/explorer" element={<MoleculeExplorerPage />} />
      <Route path="/predict" element={<PredictionPage />} />
      <Route path="/screening" element={<ScreeningPage />} />
      <Route path="/models" element={<ModelComparisonPage />} />
      <Route path="/analytics" element={<AnalyticsPage />} />
      <Route path="/history" element={<HistoryPage />} />
      <Route path="/status" element={<SystemStatusPage />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  </AppShell>
);

export const App: React.FC = () => (
  <ThemeProvider>
    <ToastProvider>
      <BrowserRouter>
        <AppRoutes />
      </BrowserRouter>
    </ToastProvider>
  </ThemeProvider>
);

export default App;
