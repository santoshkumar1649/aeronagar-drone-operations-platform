import { useState } from "react";
import { CheckCircle2, Navigation, Plane, Plus, ShieldCheck, XCircle } from "lucide-react";
import { api } from "../api/client";

const CORRIDOR_PRESETS = {
  "Seed Access Survey (Safe)": {
    zone_id: "Z-SAR-02",
    altitude_m: 75,
    waypoints: [
      { lat: 16.494, lng: 80.520 },
      { lat: 16.499, lng: 80.531 },
      { lat: 16.503, lng: 80.538 },
    ],
  },
  "Rayapudi Utility Corridor (Caution)": {
    zone_id: "Z-RAY-04",
    altitude_m: 70,
    waypoints: [
      { lat: 16.526, lng: 80.483 },
      { lat: 16.532, lng: 80.491 },
      { lat: 16.528, lng: 80.499 },
    ],
  },
  "Secretariat VIP Core (No-Fly Violation)": {
    zone_id: "Z-GOV-01",
    altitude_m: 75,
    waypoints: [
      { lat: 16.512, lng: 80.509 },
      { lat: 16.5165, lng: 80.5165 },
      { lat: 16.520, lng: 80.522 },
    ],
  },
};

function statusBadge(status) {
  const map = {
    ACTIVE: "badge-green",
    IN_PROGRESS: "badge-green",
    READY: "badge-blue",
    PLANNED: "badge-blue",
    COMPLETED: "badge-slate",
    CHARGING: "badge-amber",
    MAINTENANCE: "badge-red",
    ABORTED: "badge-red",
  };
  return map[status] || "badge-slate";
}

export default function FleetMissionsTab({ drones, missions, zones, onRefresh }) {
  const [preset, setPreset] = useState("Seed Access Survey (Safe)");
  const [title, setTitle] = useState("Amaravati Corridor Photogrammetry Run");
  const [missionType, setMissionType] = useState("INFRASTRUCTURE_INSPECTION");
  const [droneCode, setDroneCode] = useState(drones[0]?.drone_code || "AN-UAV-01");
  const [altitudeM, setAltitudeM] = useState(75);
  const [speedMps, setSpeedMps] = useState(9.5);
  const [windMps, setWindMps] = useState(6.2);
  const [corridorResult, setCorridorResult] = useState(null);
  const [feedback, setFeedback] = useState(null);
  const [busy, setBusy] = useState(false);

  const [newDrone, setNewDrone] = useState({
    drone_code: "",
    name: "",
    model: "DJI Matrice 350 RTK",
    payload: "45MP RGB + RTK",
    assigned_zone: "Z-GOV-01",
    battery_pct: 98,
  });

  const activePreset = CORRIDOR_PRESETS[preset];

  const handleCheckCorridor = async () => {
    setBusy(true);
    setFeedback(null);
    try {
      const selectedDrone = drones.find((d) => d.drone_code === droneCode);
      const res = await api.checkCorridor({
        altitude_m: Number(altitudeM),
        wind_mps: Number(windMps),
        battery_pct: selectedDrone?.battery_pct ?? 85,
        waypoints: activePreset.waypoints,
      });
      setCorridorResult(res);
    } catch (err) {
      setFeedback({ type: "error", text: err.message });
    } finally {
      setBusy(false);
    }
  };

  const handleCreateMission = async (e) => {
    e.preventDefault();
    setBusy(true);
    setFeedback(null);
    try {
      const created = await api.createMission({
        title,
        mission_type: missionType,
        zone_id: activePreset.zone_id,
        drone_code: droneCode,
        altitude_m: Number(altitudeM),
        speed_mps: Number(speedMps),
        waypoints: activePreset.waypoints,
      });
      setFeedback({
        type: "success",
        text: `Mission ${created.mission_code} planned (${created.distance_km} km, clearance: ${created.geofence_clearance}).`,
      });
      await onRefresh();
    } catch (err) {
      setFeedback({ type: "error", text: err.message });
    } finally {
      setBusy(false);
    }
  };

  const handleMissionStatus = async (code, status) => {
    try {
      await api.updateMissionStatus(code, status);
      await onRefresh();
    } catch (err) {
      setFeedback({ type: "error", text: err.message });
    }
  };

  const handleRegisterDrone = async (e) => {
    e.preventDefault();
    setBusy(true);
    setFeedback(null);
    try {
      await api.createDrone({
        ...newDrone,
        battery_pct: Number(newDrone.battery_pct),
      });
      setNewDrone({ ...newDrone, drone_code: "", name: "" });
      setFeedback({ type: "success", text: `Drone ${newDrone.drone_code.toUpperCase()} added to Amaravati fleet.` });
      await onRefresh();
    } catch (err) {
      setFeedback({ type: "error", text: err.message });
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      {feedback && (
        <div className={`alert-banner ${feedback.type === "error" ? "alert-error" : "alert-success"}`}>
          {feedback.type === "error" ? <XCircle size={17} /> : <CheckCircle2 size={17} />}
          <span>{feedback.text}</span>
        </div>
      )}

      <div className="grid-equal">
        <div className="card">
          <div className="card-header">
            <h3>
              <Navigation size={17} color="#38bdf8" /> Autonomous Mission Planner &amp; GIS Pre-Flight Check
            </h3>
          </div>
          <form onSubmit={handleCreateMission} style={{ display: "flex", flexDirection: "column", gap: 12 }}>
            <div className="form-grid">
              <div className="field">
                <label>Mission Title</label>
                <input value={title} onChange={(e) => setTitle(e.target.value)} required />
              </div>
              <div className="field">
                <label>Corridor Preset</label>
                <select
                  value={preset}
                  onChange={(e) => {
                    const next = e.target.value;
                    setPreset(next);
                    setAltitudeM(CORRIDOR_PRESETS[next].altitude_m);
                    setCorridorResult(null);
                  }}
                >
                  {Object.keys(CORRIDOR_PRESETS).map((key) => (
                    <option key={key} value={key}>
                      {key}
                    </option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label>Assigned Drone</label>
                <select value={droneCode} onChange={(e) => setDroneCode(e.target.value)}>
                  {drones.map((d) => (
                    <option key={d.drone_code} value={d.drone_code}>
                      {d.drone_code} — {d.name} ({d.status}, {d.battery_pct}%)
                    </option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label>Mission Type</label>
                <select value={missionType} onChange={(e) => setMissionType(e.target.value)}>
                  <option value="INFRASTRUCTURE_INSPECTION">Infrastructure Inspection</option>
                  <option value="GEOSPATIAL_MAPPING">Geospatial Mapping</option>
                  <option value="CONSTRUCTION_PROGRESS">Construction Progress</option>
                  <option value="SAFETY_SURVEILLANCE">Safety Surveillance</option>
                </select>
              </div>
              <div className="field">
                <label>Altitude (m AGL)</label>
                <input type="number" min="15" max="180" value={altitudeM} onChange={(e) => setAltitudeM(e.target.value)} />
              </div>
              <div className="field">
                <label>Surface Wind (m/s)</label>
                <input type="number" step="0.5" min="0" max="25" value={windMps} onChange={(e) => setWindMps(e.target.value)} />
              </div>
            </div>

            <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
              <button type="button" className="btn" onClick={handleCheckCorridor} disabled={busy}>
                <ShieldCheck size={15} /> Run GIS Pre-Flight Check
              </button>
              <button type="submit" className="btn btn-primary" disabled={busy}>
                <Plus size={15} /> Schedule Mission
              </button>
            </div>
          </form>

          {corridorResult && (
            <div
              className={`alert-banner ${
                corridorResult.approved
                  ? corridorResult.warnings.length
                    ? "alert-warn"
                    : "alert-success"
                  : "alert-error"
              }`}
              style={{ flexDirection: "column", gap: 6 }}
            >
              <strong>
                Airspace Clearance: {corridorResult.clearance} · {corridorResult.distance_km} km · ~
                {corridorResult.estimated_duration_min} min · Est. Battery Draw {corridorResult.estimated_battery_draw_pct}%
              </strong>
              {corridorResult.violations.map((v, i) => (
                <div key={i}>
                  [BLOCKED] {v.name}: {v.reason}
                </div>
              ))}
              {corridorResult.warnings.map((w, i) => (
                <div key={i}>
                  [CAUTION] {w.name}: {w.reason}
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="card">
          <div className="card-header">
            <h3>
              <Plane size={17} color="#22c55e" /> Register UAV to Amaravati Fleet
            </h3>
          </div>
          <form onSubmit={handleRegisterDrone} style={{ display: "flex", flexDirection: "column", gap: 12 }}>
            <div className="form-grid">
              <div className="field">
                <label>UAV Code</label>
                <input
                  placeholder="AN-UAV-07"
                  value={newDrone.drone_code}
                  onChange={(e) => setNewDrone({ ...newDrone, drone_code: e.target.value })}
                  required
                />
              </div>
              <div className="field">
                <label>Callsign Name</label>
                <input
                  placeholder="Velagapudi-Scout"
                  value={newDrone.name}
                  onChange={(e) => setNewDrone({ ...newDrone, name: e.target.value })}
                  required
                />
              </div>
              <div className="field">
                <label>Platform Model</label>
                <input
                  value={newDrone.model}
                  onChange={(e) => setNewDrone({ ...newDrone, model: e.target.value })}
                  required
                />
              </div>
              <div className="field">
                <label>Sensor Payload</label>
                <input
                  value={newDrone.payload}
                  onChange={(e) => setNewDrone({ ...newDrone, payload: e.target.value })}
                  required
                />
              </div>
              <div className="field">
                <label>Assigned Zone</label>
                <select
                  value={newDrone.assigned_zone}
                  onChange={(e) => setNewDrone({ ...newDrone, assigned_zone: e.target.value })}
                >
                  {(zones?.features || []).map((z) => (
                    <option key={z.properties.zone_id} value={z.properties.zone_id}>
                      {z.properties.zone_id} — {z.properties.name}
                    </option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label>Battery %</label>
                <input
                  type="number"
                  min="10"
                  max="100"
                  value={newDrone.battery_pct}
                  onChange={(e) => setNewDrone({ ...newDrone, battery_pct: e.target.value })}
                />
              </div>
            </div>
            <div>
              <button type="submit" className="btn btn-primary" disabled={busy}>
                <Plus size={15} /> Register UAV
              </button>
            </div>
          </form>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <h3>Active &amp; Scheduled Missions ({missions.length})</h3>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Code</th>
                <th>Title</th>
                <th>Zone</th>
                <th>UAV</th>
                <th>Distance</th>
                <th>Clearance</th>
                <th>Progress</th>
                <th>Status</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {missions.map((m) => (
                <tr key={m.mission_code}>
                  <td className="mono">{m.mission_code}</td>
                  <td>
                    <strong>{m.title}</strong>
                    <div className="muted">{m.mission_type}</div>
                  </td>
                  <td className="mono">{m.zone_id}</td>
                  <td className="mono">{m.drone_code}</td>
                  <td className="mono">{m.distance_km} km</td>
                  <td>
                    <span className={`badge ${m.geofence_clearance === "CLEARED" ? "badge-green" : "badge-amber"}`}>
                      {m.geofence_clearance}
                    </span>
                  </td>
                  <td style={{ minWidth: 110 }}>
                    <div className="progress-track">
                      <div className="progress-fill" style={{ width: `${m.progress_pct}%` }} />
                    </div>
                    <span className="mono muted">{m.progress_pct}%</span>
                  </td>
                  <td>
                    <span className={`badge ${statusBadge(m.status)}`}>{m.status}</span>
                  </td>
                  <td>
                    <div style={{ display: "flex", gap: 6 }}>
                      {m.status === "PLANNED" && (
                        <button className="btn btn-sm" onClick={() => handleMissionStatus(m.mission_code, "IN_PROGRESS")}>
                          Launch
                        </button>
                      )}
                      {m.status === "IN_PROGRESS" && (
                        <button className="btn btn-sm" onClick={() => handleMissionStatus(m.mission_code, "COMPLETED")}>
                          Complete
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <h3>Amaravati UAV Fleet Inventory ({drones.length})</h3>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Code</th>
                <th>Name &amp; Model</th>
                <th>Payload</th>
                <th>Zone</th>
                <th>Battery</th>
                <th>Flight Hours</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {drones.map((d) => (
                <tr key={d.drone_code}>
                  <td className="mono">{d.drone_code}</td>
                  <td>
                    <strong>{d.name}</strong>
                    <div className="muted">{d.model}</div>
                  </td>
                  <td>{d.payload}</td>
                  <td className="mono">{d.assigned_zone}</td>
                  <td className="mono">{d.battery_pct}%</td>
                  <td className="mono">{d.flight_hours} h</td>
                  <td>
                    <span className={`badge ${statusBadge(d.status)}`}>{d.status}</span>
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
