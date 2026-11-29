import { useCallback, useEffect, useState } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { operationsApi } from "./api/client";
import OperationsShell from "./components/OperationsShell";
import DashboardPage from "./pages/DashboardPage";
import DronesPage from "./pages/DronesPage";
import MissionsPage from "./pages/MissionsPage";
import AlertsPage from "./pages/AlertsPage";

export default function App() {
  const [data, setData] = useState({ dashboard: null, drones: [], missions: [], alerts: [] });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const refresh = useCallback(async () => {
    setLoading(true); setError("");
    try {
      const [dashboard, drones, missions, alerts] = await Promise.all([
        operationsApi.getDashboard(), operationsApi.getDrones(), operationsApi.getMissions(), operationsApi.getAlerts(),
      ]);
      setData({ dashboard, drones, missions, alerts });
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
      <Route path="/alerts" element={<AlertsPage alerts={data.alerts} />} />
      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>}
  </OperationsShell>;
}
