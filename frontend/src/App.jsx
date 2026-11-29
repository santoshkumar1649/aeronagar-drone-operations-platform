import { useCallback, useEffect, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import {
  Building2,
  Compass,
  LayoutDashboard,
  Plane,
  RefreshCw,
  ScanSearch,
  ShieldAlert,
} from "lucide-react";
import { api } from "./api/client";
import OverviewTab from "./components/OverviewTab";
import FleetMissionsTab from "./components/FleetMissionsTab";
import AiInspectionLab from "./components/AiInspectionLab";
import ConstructionTab from "./components/ConstructionTab";
import SafetyTab from "./components/SafetyTab";

const NAV_ITEMS = [
  { id: "overview", label: "Command Overview", icon: LayoutDashboard },
  { id: "fleet", label: "Fleet & Missions", icon: Plane },
  { id: "ai", label: "AI Inspection Lab", icon: ScanSearch },
  { id: "construction", label: "Construction Progress", icon: Building2 },
  { id: "safety", label: "Safety & Geofences", icon: ShieldAlert },
];

export default function App() {
  const location = useLocation();
  const navigate = useNavigate();
  const initialTab = (() => {
    const param = new URLSearchParams(window.location.search).get("tab");
    return NAV_ITEMS.some((item) => item.id === param) ? param : "overview";
  })();
  const [tab, setTab] = useState(initialTab);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [overview, setOverview] = useState(null);
  const [zones, setZones] = useState(null);
  const [geofences, setGeofences] = useState(null);
  const [drones, setDrones] = useState([]);
  const [missions, setMissions] = useState([]);
  const [inspections, setInspections] = useState([]);
  const [samples, setSamples] = useState([]);
  const [constructionSites, setConstructionSites] = useState([]);
  const [safetyAlerts, setSafetyAlerts] = useState([]);

  const loadAll = useCallback(async () => {
    setError("");
    try {
      const [ov, zn, gf, dr, ms, ins, smp, cs, sa] = await Promise.all([
        api.getOverview(),
        api.getZones(),
        api.getGeofences(),
        api.getDrones(),
        api.getMissions(),
        api.getInspections(),
        api.getInspectionSamples(),
        api.getConstructionSites(),
        api.getSafetyAlerts(),
      ]);
      setOverview(ov);
      setZones(zn);
      setGeofences(gf);
      setDrones(dr);
      setMissions(ms);
      setInspections(ins);
      setSamples(smp);
      setConstructionSites(cs);
      setSafetyAlerts(sa);
    } catch (err) {
      setError(err.message || "Failed to connect to AeroNagar backend API.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  useEffect(() => {
    const routeTab = new URLSearchParams(location.search).get("tab");
    if (NAV_ITEMS.some((item) => item.id === routeTab)) setTab(routeTab);
  }, [location.search]);

  const navigateToTab = (nextTab) => {
    setTab(nextTab);
    navigate(`/dashboard?tab=${nextTab}`);
  };

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-badge">
            <Compass size={20} />
          </div>
          <div>
            <h1>AeroNagar</h1>
            <p>Amaravati UAV Ops</p>
          </div>
        </div>

        <nav className="nav-list">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <button
                key={item.id}
                type="button"
                className={`nav-btn ${tab === item.id ? "active" : ""}`}
                onClick={() => navigateToTab(item.id)}
              >
                <Icon size={17} />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="sidebar-footer">
          <strong>Sector: Amaravati Capital Region</strong>
          <div>16.5131° N, 80.5165° E</div>
          <div style={{ marginTop: 6 }}>
            AI Defect Detection · GIS Airspace Validation · Infra Progress Tracking
          </div>
        </div>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <div className="topbar-title">
            <h2>{NAV_ITEMS.find((n) => n.id === tab)?.label}</h2>
            <span>Unified Drone Operations, AI Inspection &amp; Geospatial Intelligence for Amaravati</span>
          </div>
          <div className="topbar-actions">
            <div className="live-pill">
              <span className="pulse-dot" />
              Telemetry Online
            </div>
            <button type="button" className="btn" onClick={loadAll}>
              <RefreshCw size={14} /> Refresh
            </button>
          </div>
        </header>

        <main className="content">
          {error && <div className="alert-banner alert-error">{error}</div>}
          {loading ? (
            <div className="card">Loading Amaravati telemetry and geospatial layers...</div>
          ) : (
            <>
              {tab === "overview" && (
                <OverviewTab
                  overview={overview}
                  zones={zones}
                  geofences={geofences}
                  drones={drones}
                  missions={missions}
                  inspections={inspections}
                  constructionSites={constructionSites}
                  safetyAlerts={safetyAlerts}
                  onNavigate={navigateToTab}
                />
              )}
              {tab === "fleet" && (
                <FleetMissionsTab
                  drones={drones}
                  missions={missions}
                  zones={zones}
                  onRefresh={loadAll}
                />
              )}
              {tab === "ai" && (
                <AiInspectionLab
                  inspections={inspections}
                  samples={samples}
                  zones={zones}
                  onRefresh={loadAll}
                />
              )}
              {tab === "construction" && (
                <ConstructionTab sites={constructionSites} onRefresh={loadAll} />
              )}
              {tab === "safety" && (
                <SafetyTab
                  alerts={safetyAlerts}
                  geofences={geofences}
                  drones={drones}
                  zones={zones}
                  onRefresh={loadAll}
                />
              )}
            </>
          )}
        </main>
      </div>
    </div>
  );
}
