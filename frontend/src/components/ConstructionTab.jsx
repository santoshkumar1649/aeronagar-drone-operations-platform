import { useState } from "react";
import { Building2, CheckCircle2 } from "lucide-react";
import { api } from "../api/client";

function siteBadge(status) {
  return {
    AHEAD: "badge-green",
    ON_TRACK: "badge-blue",
    AT_RISK: "badge-amber",
    DELAYED: "badge-red",
  }[status] || "badge-slate";
}

export default function ConstructionTab({ sites, onRefresh }) {
  const [selectedCode, setSelectedCode] = useState(sites[0]?.site_code || "CON-AMR-03");
  const current = sites.find((s) => s.site_code === selectedCode) || sites[0];

  const [actualPct, setActualPct] = useState(current?.actual_pct ?? 54);
  const [status, setStatus] = useState(current?.status ?? "DELAYED");
  const [notes, setNotes] = useState(current?.notes ?? "");
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);

  const handleSelectSite = (code) => {
    setSelectedCode(code);
    const found = sites.find((s) => s.site_code === code);
    if (found) {
      setActualPct(found.actual_pct);
      setStatus(found.status);
      setNotes(found.notes);
    }
  };

  const handleUpdate = async (e) => {
    e.preventDefault();
    setBusy(true);
    setMsg("");
    try {
      await api.updateConstructionSite(selectedCode, {
        actual_pct: Number(actualPct),
        status,
        notes,
      });
      setMsg(`Updated aerial construction survey log for ${selectedCode}.`);
      await onRefresh();
    } catch (err) {
      setMsg(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      {msg && (
        <div className="alert-banner alert-success">
          <CheckCircle2 size={16} />
          <span>{msg}</span>
        </div>
      )}

      <div className="card">
        <div className="card-header">
          <h3>
            <Building2 size={17} color="#a855f7" /> Amaravati Capital Infrastructure Progress Tracker
          </h3>
          <span className="muted">Planned vs. Drone-Verified Actual Completion</span>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          {sites.map((site) => (
            <div
              key={site.site_code}
              style={{
                padding: 14,
                borderRadius: 12,
                border: "1px solid var(--border)",
                background: "#0a1224",
                display: "flex",
                flexDirection: "column",
                gap: 8,
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
                <div>
                  <strong>{site.name}</strong>{" "}
                  <span className="mono muted">
                    ({site.site_code} · {site.zone_id})
                  </span>
                  <div className="muted">
                    {site.category} · Contractor: {site.contractor} · Budget: ₹{site.budget_crore} Cr · Target: {site.target_date}
                  </div>
                </div>
                <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                  <span className="mono">
                    Variance: {site.variance_pct >= 0 ? `+${site.variance_pct}%` : `${site.variance_pct}%`}
                  </span>
                  <span className={`badge ${siteBadge(site.status)}`}>{site.status}</span>
                </div>
              </div>

              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
                <div>
                  <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.76rem", marginBottom: 4 }}>
                    <span className="muted">Planned Schedule</span>
                    <span className="mono">{site.planned_pct}%</span>
                  </div>
                  <div className="progress-track">
                    <div className="progress-fill" style={{ width: `${site.planned_pct}%`, background: "#64748b" }} />
                  </div>
                </div>
                <div>
                  <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.76rem", marginBottom: 4 }}>
                    <span className="muted">Drone-Verified Actual</span>
                    <span className="mono">{site.actual_pct}%</span>
                  </div>
                  <div className="progress-track">
                    <div className="progress-fill" style={{ width: `${site.actual_pct}%` }} />
                  </div>
                </div>
              </div>

              <div className="muted">
                Last Aerial Survey ({site.last_survey_date}): {site.notes}
              </div>
            </div>
          ))}
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <h3>Log Aerial Progress Verification Update</h3>
        </div>
        <form onSubmit={handleUpdate} style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          <div className="form-grid">
            <div className="field">
              <label>Construction Site</label>
              <select value={selectedCode} onChange={(e) => handleSelectSite(e.target.value)}>
                {sites.map((s) => (
                  <option key={s.site_code} value={s.site_code}>
                    {s.site_code} — {s.name}
                  </option>
                ))}
              </select>
            </div>
            <div className="field">
              <label>Verified Actual %</label>
              <input
                type="number"
                step="0.5"
                min="0"
                max="100"
                value={actualPct}
                onChange={(e) => setActualPct(e.target.value)}
              />
            </div>
            <div className="field">
              <label>Schedule Status</label>
              <select value={status} onChange={(e) => setStatus(e.target.value)}>
                <option value="AHEAD">AHEAD</option>
                <option value="ON_TRACK">ON_TRACK</option>
                <option value="AT_RISK">AT_RISK</option>
                <option value="DELAYED">DELAYED</option>
              </select>
            </div>
            <div className="field">
              <label>Aerial Survey Notes</label>
              <input value={notes} onChange={(e) => setNotes(e.target.value)} required />
            </div>
          </div>
          <div>
            <button type="submit" className="btn btn-primary" disabled={busy}>
              Save Survey Progress
            </button>
          </div>
        </form>
      </div>
    </>
  );
}
