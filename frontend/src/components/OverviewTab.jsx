import {
  Activity,
  AlertTriangle,
  BatteryCharging,
  Building2,
  MapPin,
  Plane,
  ScanSearch,
  ShieldAlert,
} from "lucide-react";
import AmaravatiMap from "./AmaravatiMap";

function severityBadge(severity) {
  const map = {
    CRITICAL: "badge-red",
    HIGH: "badge-amber",
    MEDIUM: "badge-blue",
    LOW: "badge-green",
  };
  return map[severity] || "badge-slate";
}

export default function OverviewTab({
  overview,
  zones,
  geofences,
  drones,
  missions,
  inspections,
  constructionSites,
  safetyAlerts,
  onNavigate,
}) {
  if (!overview) return null;

  const openAlerts = safetyAlerts.filter((a) => !a.resolved);
  const sevCounts = overview.inspections.severity_breakdown || {};
  const maxSev = Math.max(1, ...Object.values(sevCounts));

  return (
    <>
      <div className="kpi-grid">
        <div className="kpi-card">
          <div className="kpi-head">
            <span>Active Fleet</span>
            <Plane size={16} color="#38bdf8" />
          </div>
          <div className="kpi-value">
            {overview.fleet.active} / {overview.fleet.total}
          </div>
          <div className="kpi-sub">
            {overview.fleet.ready} ready · Avg battery {overview.fleet.avg_battery_pct}%
          </div>
        </div>

        <div className="kpi-card">
          <div className="kpi-head">
            <span>Flight Corridors</span>
            <Activity size={16} color="#22c55e" />
          </div>
          <div className="kpi-value">{overview.missions.total_corridor_km} km</div>
          <div className="kpi-sub">
            {overview.missions.in_progress} active · {overview.missions.completed} completed
          </div>
        </div>

        <div className="kpi-card">
          <div className="kpi-head">
            <span>AI Defect Findings</span>
            <ScanSearch size={16} color="#f59e0b" />
          </div>
          <div className="kpi-value">{overview.inspections.open} Open</div>
          <div className="kpi-sub">
            {overview.inspections.high_or_critical} high/critical requiring triage
          </div>
        </div>

        <div className="kpi-card">
          <div className="kpi-head">
            <span>Amaravati Build Progress</span>
            <Building2 size={16} color="#a855f7" />
          </div>
          <div className="kpi-value">{overview.construction.avg_actual_pct}%</div>
          <div className="kpi-sub">
            Target {overview.construction.avg_planned_pct}% · {overview.construction.delayed_or_at_risk} sites flagged
          </div>
        </div>

        <div className="kpi-card">
          <div className="kpi-head">
            <span>Safety &amp; Airspace Alerts</span>
            <ShieldAlert size={16} color={openAlerts.length > 0 ? "#ef4444" : "#22c55e"} />
          </div>
          <div className="kpi-value">{openAlerts.length} Active</div>
          <div className="kpi-sub">{overview.safety.total_alerts} total logged events</div>
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <h3>
              <MapPin size={17} color="#38bdf8" /> Amaravati Geospatial Command Map
            </h3>
            <button type="button" className="btn btn-sm" onClick={() => onNavigate("fleet")}>
              Plan Mission
            </button>
          </div>
          <AmaravatiMap
            zones={zones}
            geofences={geofences}
            drones={drones}
            missions={missions}
            inspections={inspections}
            constructionSites={constructionSites}
            height={410}
          />
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
          <div className="card">
            <div className="card-header">
              <h3>
                <AlertTriangle size={17} color="#f59e0b" /> Inspection Severity Breakdown
              </h3>
              <button type="button" className="btn btn-sm" onClick={() => onNavigate("ai")}>
                Open AI Lab
              </button>
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              {["CRITICAL", "HIGH", "MEDIUM", "LOW"].map((level) => {
                const count = sevCounts[level] || 0;
                const pct = Math.round((count / maxSev) * 100);
                return (
                  <div key={level} style={{ display: "flex", flexDirection: "column", gap: 4 }}>
                    <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.8rem" }}>
                      <span className={`badge ${severityBadge(level)}`}>{level}</span>
                      <span className="mono">{count} findings</span>
                    </div>
                    <div className="progress-track">
                      <div className="progress-fill" style={{ width: `${pct}%` }} />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          <div className="card">
            <div className="card-header">
              <h3>
                <BatteryCharging size={17} color="#22c55e" /> Active Safety &amp; Telemetry Feed
              </h3>
              <button type="button" className="btn btn-sm" onClick={() => onNavigate("safety")}>
                View All
              </button>
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              {openAlerts.length === 0 ? (
                <div className="alert-banner alert-success">All Amaravati airspace &amp; fleet alerts resolved.</div>
              ) : (
                openAlerts.slice(0, 4).map((alert) => (
                  <div
                    key={alert.alert_code}
                    style={{
                      padding: "10px 12px",
                      borderRadius: 10,
                      border: "1px solid var(--border)",
                      background: "#0b1326",
                      display: "flex",
                      flexDirection: "column",
                      gap: 4,
                    }}
                  >
                    <div style={{ display: "flex", justifyContent: "space-between", gap: 8 }}>
                      <strong style={{ fontSize: "0.85rem" }}>{alert.title}</strong>
                      <span className={`badge ${severityBadge(alert.severity)}`}>{alert.severity}</span>
                    </div>
                    <span className="muted">{alert.description}</span>
                    <span className="mono muted">
                      {alert.alert_code} · Zone {alert.zone_id} {alert.drone_code ? `· ${alert.drone_code}` : ""}
                    </span>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      </div>
    </>
  );
}
