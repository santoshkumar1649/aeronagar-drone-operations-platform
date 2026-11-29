import { useMemo, useState } from "react";
import { Compass, Layers, ZoomIn, ZoomOut, RotateCcw } from "lucide-react";

const BOUNDS = {
  minLat: 16.484,
  maxLat: 16.560,
  minLng: 80.472,
  maxLng: 80.562,
};

const SVG_W = 860;
const SVG_H = 470;

function project(lat, lng) {
  const x = ((lng - BOUNDS.minLng) / (BOUNDS.maxLng - BOUNDS.minLng)) * SVG_W;
  const y = SVG_H - ((lat - BOUNDS.minLat) / (BOUNDS.maxLat - BOUNDS.minLat)) * SVG_H;
  return [x, y];
}

function ringToPoints(ring) {
  return ring.map(([lng, lat]) => project(lat, lng).join(",")).join(" ");
}

const GEOFENCE_COLORS = {
  NO_FLY: { stroke: "#ef4444", fill: "rgba(239, 68, 68, 0.24)" },
  RESTRICTED: { stroke: "#f97316", fill: "rgba(249, 115, 22, 0.18)" },
  CAUTION: { stroke: "#eab308", fill: "rgba(234, 179, 8, 0.14)" },
};

const SEVERITY_FILL = {
  CRITICAL: "#ef4444",
  HIGH: "#f97316",
  MEDIUM: "#eab308",
  LOW: "#22c55e",
};

export default function AmaravatiMap({
  zones,
  geofences,
  drones,
  missions,
  inspections,
  constructionSites,
  height = 430,
}) {
  const [layers, setLayers] = useState({
    zones: true,
    geofences: true,
    corridors: true,
    drones: true,
    inspections: true,
    construction: true,
  });
  const [zoom, setZoom] = useState(1);
  const [selected, setSelected] = useState(null);

  const krishnaRiverPath = useMemo(() => {
    const pts = [
      [16.556, 80.472],
      [16.551, 80.495],
      [16.549, 80.518],
      [16.552, 80.542],
      [16.547, 80.562],
    ].map(([lat, lng]) => project(lat, lng));
    return `M ${pts.map((p) => p.join(" ")).join(" L ")}`;
  }, []);

  const toggleLayer = (key) => setLayers((prev) => ({ ...prev, [key]: !prev[key] }));

  const viewBox = useMemo(() => {
    const w = SVG_W / zoom;
    const h = SVG_H / zoom;
    const x = (SVG_W - w) / 2;
    const y = (SVG_H - h) / 2;
    return `${x} ${y} ${w} ${h}`;
  }, [zoom]);

  return (
    <div className="map-frame">
      <div className="map-toolbar">
        <div className="layer-toggles">
          <span className="muted" style={{ display: "inline-flex", alignItems: "center", gap: 5, marginRight: 4 }}>
            <Layers size={14} /> Layers:
          </span>
          {[
            ["zones", "Amaravati Zones"],
            ["geofences", "Geofences"],
            ["corridors", "Flight Paths"],
            ["drones", "UAVs"],
            ["inspections", "AI Defects"],
            ["construction", "Infra Sites"],
          ].map(([key, label]) => (
            <button
              key={key}
              type="button"
              className={`chip ${layers[key] ? "on" : ""}`}
              onClick={() => toggleLayer(key)}
            >
              {label}
            </button>
          ))}
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
          <button type="button" className="btn btn-sm" onClick={() => setZoom((z) => Math.min(2.2, +(z + 0.25).toFixed(2)))} title="Zoom in">
            <ZoomIn size={14} />
          </button>
          <button type="button" className="btn btn-sm" onClick={() => setZoom((z) => Math.max(1, +(z - 0.25).toFixed(2)))} title="Zoom out">
            <ZoomOut size={14} />
          </button>
          <button type="button" className="btn btn-sm" onClick={() => setZoom(1)} title="Reset view">
            <RotateCcw size={14} />
          </button>
        </div>
      </div>

      <svg
        viewBox={viewBox}
        style={{ width: "100%", height, display: "block", background: "linear-gradient(180deg, #081224 0%, #050a14 100%)" }}
      >
        {/* Coordinate grid */}
        {[0.2, 0.4, 0.6, 0.8].map((t) => (
          <g key={t} opacity="0.22">
            <line x1={SVG_W * t} y1={0} x2={SVG_W * t} y2={SVG_H} stroke="#334155" strokeDasharray="4 6" />
            <line x1={0} y1={SVG_H * t} x2={SVG_W} y2={SVG_H * t} stroke="#334155" strokeDasharray="4 6" />
          </g>
        ))}

        {/* Krishna River */}
        <path d={krishnaRiverPath} fill="none" stroke="rgba(14, 165, 233, 0.28)" strokeWidth="26" strokeLinecap="round" />
        <path d={krishnaRiverPath} fill="none" stroke="#38bdf8" strokeWidth="2.5" strokeDasharray="8 6" opacity="0.7" />
        <text x={410} y={44} fill="#7dd3fc" fontSize="11" fontWeight="600" opacity="0.85">
          KRISHNA RIVER CHANNEL
        </text>

        {/* Amaravati Development Zones */}
        {layers.zones &&
          (zones?.features || []).map((feat) => {
            const p = feat.properties;
            const ring = feat.geometry?.coordinates?.[0] || [];
            const [cx, cy] = project(p.center_lat, p.center_lng);
            return (
              <g
                key={p.zone_id}
                style={{ cursor: "pointer" }}
                onClick={() =>
                  setSelected({
                    type: "Zone",
                    title: p.name,
                    subtitle: `${p.zone_id} · ${p.sector}`,
                    details: `Area: ${p.area_sqkm} sq.km · Priority: ${p.priority} · Active Projects: ${p.active_projects}`,
                  })
                }
              >
                <polygon
                  points={ringToPoints(ring)}
                  fill="rgba(56, 189, 248, 0.08)"
                  stroke="#38bdf8"
                  strokeOpacity="0.45"
                  strokeWidth="1.5"
                />
                <text x={cx} y={cy - 4} textAnchor="middle" fill="#cbd5e1" fontSize="10.5" fontWeight="600">
                  {p.name.split(" & ")[0]}
                </text>
                <text x={cx} y={cy + 10} textAnchor="middle" fill="#64748b" fontSize="9" fontFamily="monospace">
                  {p.zone_id}
                </text>
              </g>
            );
          })}

        {/* Safety Geofences */}
        {layers.geofences &&
          (geofences?.features || []).map((feat) => {
            const p = feat.properties;
            const ring = feat.geometry?.coordinates?.[0] || [];
            const style = GEOFENCE_COLORS[p.restriction_level] || GEOFENCE_COLORS.CAUTION;
            return (
              <g
                key={p.geofence_id}
                style={{ cursor: "pointer" }}
                onClick={() =>
                  setSelected({
                    type: `Geofence (${p.restriction_level})`,
                    title: p.name,
                    subtitle: `${p.geofence_id} · Max Alt: ${p.max_altitude_m}m`,
                    details: p.reason,
                  })
                }
              >
                <polygon
                  points={ringToPoints(ring)}
                  fill={style.fill}
                  stroke={style.stroke}
                  strokeWidth="1.8"
                  strokeDasharray={p.restriction_level === "NO_FLY" ? "0" : "5 4"}
                />
              </g>
            );
          })}

        {/* Mission Corridors */}
        {layers.corridors &&
          missions.map((m) => {
            if (!m.waypoints?.length) return null;
            const pts = m.waypoints.map((w) => project(w.lat, w.lng).join(",")).join(" ");
            const isActive = m.status === "IN_PROGRESS";
            return (
              <g key={m.mission_code}>
                <polyline
                  points={pts}
                  fill="none"
                  stroke={isActive ? "#22c55e" : "#818cf8"}
                  strokeWidth={isActive ? "2.6" : "1.6"}
                  strokeDasharray={isActive ? "0" : "4 4"}
                  opacity="0.9"
                />
                {m.waypoints.map((w, idx) => {
                  const [wx, wy] = project(w.lat, w.lng);
                  return <circle key={idx} cx={wx} cy={wy} r={3} fill={isActive ? "#4ade80" : "#a5b4fc"} />;
                })}
              </g>
            );
          })}

        {/* Construction Sites */}
        {layers.construction &&
          constructionSites.map((site) => {
            const [sx, sy] = project(site.latitude, site.longitude);
            return (
              <g
                key={site.site_code}
                style={{ cursor: "pointer" }}
                onClick={() =>
                  setSelected({
                    type: "Construction Site",
                    title: site.name,
                    subtitle: `${site.site_code} · ${site.status}`,
                    details: `Planned ${site.planned_pct}% vs Actual ${site.actual_pct}% · Contractor: ${site.contractor}`,
                  })
                }
              >
                <rect
                  x={sx - 5}
                  y={sy - 5}
                  width={10}
                  height={10}
                  transform={`rotate(45 ${sx} ${sy})`}
                  fill="#a855f7"
                  stroke="#f3e8ff"
                  strokeWidth="1.2"
                />
              </g>
            );
          })}

        {/* AI Inspection Defect Pins */}
        {layers.inspections &&
          inspections.map((insp) => {
            const [ix, iy] = project(insp.latitude, insp.longitude);
            const color = SEVERITY_FILL[insp.severity] || "#38bdf8";
            return (
              <g
                key={insp.inspection_code}
                style={{ cursor: "pointer" }}
                onClick={() =>
                  setSelected({
                    type: `AI Defect (${insp.severity})`,
                    title: insp.asset_name,
                    subtitle: `${insp.inspection_code} · ${insp.defect_type} (${Math.round(insp.confidence * 100)}%)`,
                    details: insp.summary,
                  })
                }
              >
                <circle cx={ix} cy={iy} r={6} fill={color} stroke="#0f172a" strokeWidth="1.8" />
                <text x={ix} y={iy + 3} textAnchor="middle" fill="#0f172a" fontSize="8" fontWeight="800">
                  !
                </text>
              </g>
            );
          })}

        {/* Live UAV Markers */}
        {layers.drones &&
          drones.map((d) => {
            const [dx, dy] = project(d.latitude, d.longitude);
            const active = d.status === "ACTIVE";
            return (
              <g
                key={d.drone_code}
                style={{ cursor: "pointer" }}
                onClick={() =>
                  setSelected({
                    type: `UAV (${d.status})`,
                    title: `${d.drone_code} · ${d.name}`,
                    subtitle: `${d.model} · Battery ${d.battery_pct}%`,
                    details: `Zone: ${d.assigned_zone} · Alt: ${d.altitude_m}m · Payload: ${d.payload}`,
                  })
                }
              >
                {active && <circle cx={dx} cy={dy} r={14} fill="rgba(34, 197, 94, 0.22)" stroke="#22c55e" strokeWidth="1" />}
                <circle cx={dx} cy={dy} r={7} fill={active ? "#22c55e" : "#38bdf8"} stroke="#091021" strokeWidth="2" />
                <text x={dx + 10} y={dy + 4} fill="#f8fafc" fontSize="9.5" fontFamily="monospace" fontWeight="700">
                  {d.drone_code}
                </text>
              </g>
            );
          })}
      </svg>

      {/* Legend & Selected Feature Bar */}
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: 12,
          padding: "10px 14px",
          borderTop: "1px solid var(--border)",
          background: "#0b1222",
          flexWrap: "wrap",
          fontSize: "0.78rem",
        }}
      >
        <div style={{ display: "flex", gap: 14, flexWrap: "wrap", color: "var(--text-muted)" }}>
          <span>● <strong style={{ color: "#22c55e" }}>Green UAV</strong> Active</span>
          <span>● <strong style={{ color: "#38bdf8" }}>Blue UAV</strong> Standby</span>
          <span>◆ <strong style={{ color: "#c084fc" }}>Diamond</strong> Construction</span>
          <span>● <strong style={{ color: "#ef4444" }}>Red Zone/Pin</strong> No-Fly / Critical</span>
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: 6, color: "#cbd5e1" }}>
          <Compass size={14} color="#38bdf8" />
          {selected ? (
            <span>
              <strong>[{selected.type}] {selected.title}</strong> — {selected.subtitle} · {selected.details}
            </span>
          ) : (
            <span className="muted">Click any Amaravati zone, geofence, drone, or defect pin to inspect telemetry</span>
          )}
        </div>
      </div>
    </div>
  );
}
