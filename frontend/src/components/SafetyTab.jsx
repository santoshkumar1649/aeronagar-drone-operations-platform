import { useState } from "react";
import { CheckCircle2, Plus, ShieldAlert } from "lucide-react";
import { api } from "../api/client";

function sevBadge(sev) {
  return {
    CRITICAL: "badge-red",
    HIGH: "badge-amber",
    MEDIUM: "badge-blue",
    LOW: "badge-green",
  }[sev] || "badge-slate";
}

export default function SafetyTab({ alerts, geofences, drones, zones, onRefresh }) {
  const [title, setTitle] = useState("");
  const [alertType, setAlertType] = useState("SITE_HAZARD");
  const [severity, setSeverity] = useState("HIGH");
  const [zoneId, setZoneId] = useState("Z-MAN-05");
  const [droneCode, setDroneCode] = useState("");
  const [description, setDescription] = useState("");
  const [busy, setBusy] = useState(false);

  const handleCreate = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      await api.createSafetyAlert({
        alert_type: alertType,
        severity,
        zone_id: zoneId,
        drone_code: droneCode || null,
        title,
        description,
      });
      setTitle("");
      setDescription("");
      await onRefresh();
    } finally {
      setBusy(false);
    }
  };

  const handleResolve = async (code) => {
    await api.resolveSafetyAlert(code);
    await onRefresh();
  };

  return (
    <>
      <div className="grid-equal">
        <div className="card">
          <div className="card-header">
            <h3>
              <ShieldAlert size={17} color="#ef4444" /> Amaravati Airspace Geofence Rules
            </h3>
          </div>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Airspace Zone</th>
                  <th>Level</th>
                  <th>Ceiling</th>
                </tr>
              </thead>
              <tbody>
                {(geofences?.features || []).map((feat) => {
                  const p = feat.properties;
                  return (
                    <tr key={p.geofence_id}>
                      <td className="mono">{p.geofence_id}</td>
                      <td>
                        <strong>{p.name}</strong>
                        <div className="muted">{p.reason}</div>
                      </td>
                      <td>
                        <span
                          className={`badge ${
                            p.restriction_level === "NO_FLY"
                              ? "badge-red"
                              : p.restriction_level === "RESTRICTED"
                              ? "badge-amber"
                              : "badge-blue"
                          }`}
                        >
                          {p.restriction_level}
                        </span>
                      </td>
                      <td className="mono">{p.max_altitude_m} m</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <h3>Log Airspace or Site Safety Incident</h3>
          </div>
          <form onSubmit={handleCreate} style={{ display: "flex", flexDirection: "column", gap: 12 }}>
            <div className="form-grid">
              <div className="field">
                <label>Incident Title</label>
                <input
                  placeholder="Tower crane clearance advisory"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  required
                />
              </div>
              <div className="field">
                <label>Alert Category</label>
                <select value={alertType} onChange={(e) => setAlertType(e.target.value)}>
                  <option value="SITE_HAZARD">Site Hazard</option>
                  <option value="WEATHER_WIND">Weather / Wind Gust</option>
                  <option value="GEOFENCE_PROXIMITY">Geofence Proximity</option>
                  <option value="BATTERY_LOW">Battery Fail-Safe</option>
                </select>
              </div>
              <div className="field">
                <label>Severity</label>
                <select value={severity} onChange={(e) => setSeverity(e.target.value)}>
                  <option value="LOW">LOW</option>
                  <option value="MEDIUM">MEDIUM</option>
                  <option value="HIGH">HIGH</option>
                  <option value="CRITICAL">CRITICAL</option>
                </select>
              </div>
              <div className="field">
                <label>Zone</label>
                <select value={zoneId} onChange={(e) => setZoneId(e.target.value)}>
                  {(zones?.features || []).map((z) => (
                    <option key={z.properties.zone_id} value={z.properties.zone_id}>
                      {z.properties.zone_id}
                    </option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label>Drone (optional)</label>
                <select value={droneCode} onChange={(e) => setDroneCode(e.target.value)}>
                  <option value="">None / General Site</option>
                  {drones.map((d) => (
                    <option key={d.drone_code} value={d.drone_code}>
                      {d.drone_code}
                    </option>
                  ))}
                </select>
              </div>
            </div>
            <div className="field">
              <label>Details &amp; Mitigation</label>
              <input
                placeholder="Describe hazard, altitude restriction, or required clearance..."
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                required
              />
            </div>
            <div>
              <button type="submit" className="btn btn-primary" disabled={busy}>
                <Plus size={15} /> Log Safety Alert
              </button>
            </div>
          </form>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <h3>Safety &amp; Compliance Incident Log ({alerts.length})</h3>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Code</th>
                <th>Incident</th>
                <th>Type</th>
                <th>Zone / UAV</th>
                <th>Severity</th>
                <th>Status</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {alerts.map((a) => (
                <tr key={a.alert_code}>
                  <td className="mono">{a.alert_code}</td>
                  <td>
                    <strong>{a.title}</strong>
                    <div className="muted">{a.description}</div>
                  </td>
                  <td className="mono">{a.alert_type}</td>
                  <td className="mono">
                    {a.zone_id} {a.drone_code ? `· ${a.drone_code}` : ""}
                  </td>
                  <td>
                    <span className={`badge ${sevBadge(a.severity)}`}>{a.severity}</span>
                  </td>
                  <td>
                    <span className={`badge ${a.resolved ? "badge-green" : "badge-red"}`}>
                      {a.resolved ? "RESOLVED" : "ACTIVE"}
                    </span>
                  </td>
                  <td>
                    {!a.resolved && (
                      <button className="btn btn-sm" onClick={() => handleResolve(a.alert_code)}>
                        <CheckCircle2 size={13} /> Resolve
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </>
  );
}
