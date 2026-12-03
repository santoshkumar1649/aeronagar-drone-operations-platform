import { useCallback, useEffect, useState } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { api, operationsApi } from "./api/client";
import OperationsShell from "./components/OperationsShell";
import DashboardPage from "./pages/DashboardPage";
import DronesPage from "./pages/DronesPage";
import MissionsPage from "./pages/MissionsPage";
import AlertsPage from "./pages/AlertsPage";
import AiInspectionLab from "./components/AiInspectionLab";
import ConstructionMonitoringPage from "./pages/ConstructionMonitoringPage";
import BoundaryAnalysisPage from "./pages/BoundaryAnalysisPage";
import AirspacePage from "./pages/AirspacePage";
import DeliveriesPage from "./pages/DeliveriesPage";
import ReportsPage from "./pages/ReportsPage";

export default function App() {
  const [data, setData] = useState({ dashboard: null, drones: [], missions: [], alerts: [], inspections: [], samples: [], zones: null, constructionSites: [], deliveries: [] });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const refresh = useCallback(async () => {
    setLoading(true); setError("");
    try {
      const [dashboard, drones, missions, alerts, inspections, samples, zones, constructionSites, deliveries] = await Promise.all([
        operationsApi.getDashboard(), operationsApi.getDrones(), operationsApi.getMissions(), operationsApi.getAlerts(),
        api.getInspections(), api.getInspectionSamples(), api.getZones(), api.getConstructionSites(), api.getDeliveries(),
      ]);
      setData({ dashboard, drones, missions, alerts, inspections, samples, zones, constructionSites, deliveries });
    } catch (err) { setError(err.message || "Unable to reach the operations API."); }
    finally { setLoading(false); }
  }, []);
  useEffect(() => { refresh(); }, [refresh]);
  return <OperationsShell onRefresh={refresh}>
    {error && <div className="alert-banner alert-error">{error}</div>}
    {loading ? <div className="card page-state">Loading operations data…</div> : <Routes>
      <Route path="/dashboard" element={<DashboardPage {...data} />} />
      <Route path="/drones" element={<DronesPage drones={data.drones} onRefresh={refresh} />} />
      <Route path="/missions" element={<MissionsPage missions={data.missions} drones={data.drones} onRefresh={refresh} />} />
      <Route path="/airspace" element={<AirspacePage missions={data.missions} />} />
      <Route path="/deliveries" element={<DeliveriesPage deliveries={data.deliveries} missions={data.missions} drones={data.drones} onRefresh={refresh} />} />
      <Route path="/reports" element={<ReportsPage />} />
      <Route path="/inspections" element={<div className="page-stack"><div className="page-intro"><div><div className="eyebrow">COMPUTER VISION</div><h2>AI Image Analysis</h2><p>Upload inspection imagery and review persisted detections. Results are model output, not proof of site conditions.</p></div><span className="data-badge">IMAGE ANALYSIS ONLY</span></div><AiInspectionLab {...data} onRefresh={refresh} /></div>} />
      <Route path="/construction" element={<ConstructionMonitoringPage sites={data.constructionSites} onRefresh={refresh} />} />
      <Route path="/boundaries" element={<BoundaryAnalysisPage />} />
      <Route path="/alerts" element={<AlertsPage alerts={data.alerts} />} />
      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>}
  </OperationsShell>;
}
