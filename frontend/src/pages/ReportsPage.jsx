import { useCallback, useEffect, useState } from "react";
import { Activity, Download, FileBarChart2, RefreshCw } from "lucide-react";
import { api } from "../api/client";

const datasets = [
  ["deliveries", "Medicine deliveries"], ["missions", "Flight missions"], ["inspections", "AI inspections"],
  ["comparisons", "Construction comparisons"], ["validations", "Airspace validations"],
];
const value = (group, key) => group?.[key] ?? 0;

function StatList({ items }) {
  return <div className="report-stat-list">{items.map(([label, number]) => <div key={label}><span>{label}</span><strong>{number}</strong></div>)}</div>;
}

function Section({ title, children }) {
  return <section className="card report-section"><div className="card-header"><h3>{title}</h3></div>{children}</section>;
}

export default function ReportsPage() {
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [downloading, setDownloading] = useState("");
  const [exportError, setExportError] = useState("");

  const load = useCallback(async () => {
    setLoading(true); setError("");
    try { setSummary(await api.getReportSummary()); } catch (err) { setError(err.message); } finally { setLoading(false); }
  }, []);
  useEffect(() => { load(); }, [load]);

  const download = async (dataset) => {
    setDownloading(dataset); setExportError("");
    try {
      const blob = await api.downloadReport(dataset);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a"); link.href = url; link.download = `aeronagar-${dataset}.csv`; link.click(); URL.revokeObjectURL(url);
    } catch (err) { setExportError(`${dataset}.csv: ${err.message}`); } finally { setDownloading(""); }
  };

  if (loading) return <div className="page-state card">Loading persisted reporting data…</div>;
  return <div className="page-stack">
    <div className="page-intro"><div><div className="eyebrow">OPERATIONS REPORTING</div><h2>Reports & exports</h2><p>Operational totals and activity generated from persisted AeroNagar records.</p></div><div className="header-actions"><span className="data-badge">DATABASE RECORDS</span><button className="btn btn-sm" onClick={load}><RefreshCw size={14} /> Refresh</button></div></div>
    {error && <div className="alert-banner alert-error">{error} <button className="btn btn-sm" onClick={load}>Retry</button></div>}
    {!summary ? null : <>
      <div className="metric-grid">
        {[["Total drones", value(summary.drones, "total"), "blue"], ["Available drones", value(summary.drones, "available"), "green"], ["Assigned drones", value(summary.drones, "assigned"), "purple"], ["Active missions", value(summary.missions, "in_progress"), "amber"], ["Total deliveries", value(summary.deliveries, "total"), "blue"]].map(([label, number, color]) => <div className="metric-card" key={label}><div className={`metric-icon ${color}`}><FileBarChart2 size={19} /></div><div><span>{label}</span><strong>{number}</strong></div></div>)}
      </div>
      <div className="report-section-grid">
        <Section title="Drone fleet"><StatList items={[["Total", value(summary.drones, "total")], ["Available", value(summary.drones, "available")], ["Assigned", value(summary.drones, "assigned")], ["Inactive", value(summary.drones, "inactive")], ["Average battery", `${value(summary.drones, "average_battery_pct")}%`]]} /></Section>
        <Section title="Mission lifecycle"><StatList items={[["Total", value(summary.missions, "total")], ["Pending", value(summary.missions, "pending")], ["Assigned", value(summary.missions, "assigned")], ["In progress", value(summary.missions, "in_progress")], ["Completed", value(summary.missions, "completed")], ["Cancelled", value(summary.missions, "cancelled")]]} /></Section>
        <Section title="Medicine delivery lifecycle"><StatList items={[["Total", value(summary.deliveries, "total")], ["Scheduled", value(summary.deliveries, "scheduled")], ["Assigned", value(summary.deliveries, "assigned")], ["In transit", value(summary.deliveries, "in_transit")], ["Delivered", value(summary.deliveries, "delivered")], ["Failed / cancelled", value(summary.deliveries, "failed") + value(summary.deliveries, "cancelled")]]} /></Section>
        <Section title="AI inspections"><StatList items={[["Total stored", value(summary.inspections, "total")], ["Open", value(summary.inspections, "open")], ["Acknowledged", value(summary.inspections, "acknowledged")], ["Resolved", value(summary.inspections, "resolved")], ["High / critical", value(summary.inspections, "high_or_critical")]]} /></Section>
        <Section title="Construction monitoring"><StatList items={[["Projects", value(summary.construction_projects, "total")], ["On track", value(summary.construction_projects, "on_track")], ["At risk", value(summary.construction_projects, "at_risk")], ["Delayed", value(summary.construction_projects, "delayed")], ["Comparisons", value(summary.construction_comparisons, "total")]]} /></Section>
        <Section title="Airspace validation"><StatList items={[["Total", value(summary.safety_validations, "total")], ["PASS", value(summary.safety_validations, "pass")], ["CAUTION", value(summary.safety_validations, "caution")], ["RESTRICTED", value(summary.safety_validations, "restricted")], ["NO-FLY", value(summary.safety_validations, "no_fly")], ["Unclassified legacy", value(summary.safety_validations, "unknown")]]} /><p className="muted report-note">Demonstration-zone screening only; this is not official flight authorization.</p></Section>
      </div>
      <Section title="Recent operations activity"><div className="table-wrap"><table><thead><tr><th>Type</th><th>Record</th><th>Title</th><th>Status</th><th>Created</th></tr></thead><tbody>{(summary.recent_activity || []).map((item) => <tr key={`${item.type}-${item.code}`}><td>{item.type}</td><td>{item.code}</td><td>{item.title}</td><td><span className={`status-chip ${String(item.status).toLowerCase()}`}>{item.status}</span></td><td>{item.created_at || "—"}</td></tr>)}</tbody></table>{!summary.recent_activity?.length && <div className="empty-state">No persisted operations yet.</div>}</div></Section>
      <Section title="Export persisted datasets"><p className="muted">CSV files contain records from the corresponding database tables. Reporting-period filtering is unavailable because the existing modules use mixed operational timestamps.</p>{exportError && <div className="alert-banner alert-error">{exportError}</div>}<div className="report-export-grid">{datasets.map(([dataset, label]) => <button className="btn" key={dataset} onClick={() => download(dataset)} disabled={downloading === dataset}><Download size={15} /> {downloading === dataset ? "Preparing…" : `${label} CSV`}</button>)}</div></Section>
    </>}
  </div>;
}
