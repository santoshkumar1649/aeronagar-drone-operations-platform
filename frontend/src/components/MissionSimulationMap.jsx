import { MapPin, Navigation } from "lucide-react";

const BOUNDS = { minLat: 16.484, maxLat: 16.56, minLng: 80.472, maxLng: 80.562 };
const WIDTH = 860;
const HEIGHT = 390;

function project(lat, lng) {
  return [
    ((lng - BOUNDS.minLng) / (BOUNDS.maxLng - BOUNDS.minLng)) * WIDTH,
    HEIGHT - ((lat - BOUNDS.minLat) / (BOUNDS.maxLat - BOUNDS.minLat)) * HEIGHT,
  ];
}

export default function MissionSimulationMap({ mission, drones }) {
  const route = mission?.route || [];
  const telemetry = mission?.telemetry;
  const routePoints = route.map((point) => project(point.lat, point.lng).join(",")).join(" ");
  const current = telemetry ? project(telemetry.latitude, telemetry.longitude) : null;

  return (
    <section className="card mission-map-card">
      <div className="card-header">
        <div>
          <h3><Navigation size={17} /> Mission route simulation</h3>
          <p className="muted">Demo coordinates around Amaravati · route and positions are simulated</p>
        </div>
        <span className="data-badge">SIMULATION ONLY</span>
      </div>
      <div className="mission-map-frame">
        <svg viewBox={`0 0 ${WIDTH} ${HEIGHT}`} role="img" aria-label="Simulated mission route map">
          {[0.2, 0.4, 0.6, 0.8].map((t) => <g key={t} opacity=".2"><line x1={WIDTH * t} y1="0" x2={WIDTH * t} y2={HEIGHT} stroke="#5d7896" strokeDasharray="4 6" /><line x1="0" y1={HEIGHT * t} x2={WIDTH} y2={HEIGHT * t} stroke="#5d7896" strokeDasharray="4 6" /></g>)}
          <path d="M 0 295 C 180 250 250 330 430 270 S 690 190 860 230" fill="none" stroke="#1e7594" strokeWidth="22" opacity=".22" />
          <path d="M 0 295 C 180 250 250 330 430 270 S 690 190 860 230" fill="none" stroke="#43bdd5" strokeWidth="2" strokeDasharray="8 6" opacity=".7" />
          <text x="30" y="34" fill="#8bd7e5" fontSize="12" fontWeight="700">AMARAVATI DEMO OPERATIONS AREA</text>
          <text x="30" y="53" fill="#7f9ab3" fontSize="10">Registered drone locations are not live telemetry</text>
          {route.length > 1 && <polyline points={routePoints} fill="none" stroke="#a5b4fc" strokeWidth="3" strokeDasharray="7 5" />}
          {route.map((point, index) => { const [x, y] = project(point.lat, point.lng); return <circle key={`${point.lat}-${point.lng}-${index}`} cx={x} cy={y} r="5" fill="#c4b5fd" stroke="#111827" strokeWidth="2" />; })}
          {drones.map((drone) => { const [x, y] = project(drone.latitude, drone.longitude); return <g key={drone.id}><circle cx={x} cy={y} r="8" fill={drone.status === "MAINTENANCE" ? "#e16b72" : "#47c7d5"} stroke="#07101e" strokeWidth="2" /><text x={x + 12} y={y + 4} fill="#d9f5f8" fontSize="10" fontFamily="monospace">{drone.drone_code}</text></g>; })}
          {current && <><circle cx={current[0]} cy={current[1]} r="17" fill="rgba(65, 220, 142, .18)" stroke="#4ade80" strokeWidth="2" /><circle cx={current[0]} cy={current[1]} r="6" fill="#4ade80" stroke="#07101e" strokeWidth="2" /></>}
        </svg>
      </div>
      <div className="map-legend"><span><i className="legend-route" /> Mission route</span><span><i className="legend-drone" /> Registered drone record</span><span><i className="legend-current" /> Simulated mission position</span><span><MapPin size={13} /> No physical flight control</span></div>
    </section>
  );
}
