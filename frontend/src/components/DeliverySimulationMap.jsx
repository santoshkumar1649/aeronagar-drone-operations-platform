import { MapPin, Package } from "lucide-react";

const BOUNDS = { minLat: 16.484, maxLat: 16.56, minLng: 80.472, maxLng: 80.562 };
const WIDTH = 860;
const HEIGHT = 390;

function project(lat, lng) {
  return [((lng - BOUNDS.minLng) / (BOUNDS.maxLng - BOUNDS.minLng)) * WIDTH, HEIGHT - ((lat - BOUNDS.minLat) / (BOUNDS.maxLat - BOUNDS.minLat)) * HEIGHT];
}

export default function DeliverySimulationMap({ delivery }) {
  const route = delivery?.route || [];
  const telemetry = delivery?.telemetry;
  const points = route.map((point) => project(point.lat, point.lng).join(",")).join(" ");
  const current = telemetry?.latitude != null ? project(telemetry.latitude, telemetry.longitude) : null;
  return <section className="card mission-map-card"><div className="card-header"><div><h3><Package size={17} /> Medicine delivery route</h3><p className="muted">Registered coordinates and movement are simulated</p></div><span className="data-badge">SIMULATION ONLY</span></div><div className="mission-map-frame"><svg viewBox={`0 0 ${WIDTH} ${HEIGHT}`} role="img" aria-label="Simulated medicine delivery route map"><line x1="0" y1="295" x2={WIDTH} y2="230" stroke="#1e7594" strokeWidth="22" opacity=".22" /><line x1="0" y1="295" x2={WIDTH} y2="230" stroke="#43bdd5" strokeWidth="2" strokeDasharray="8 6" opacity=".7" /><text x="30" y="34" fill="#8bd7e5" fontSize="12" fontWeight="700">AMARAVATI DEMO DELIVERY AREA</text><text x="30" y="53" fill="#7f9ab3" fontSize="10">No physical drone or medicine transport is connected</text>{route.length > 1 && <polyline points={points} fill="none" stroke="#f5b86a" strokeWidth="4" strokeDasharray="8 5" />}{route.map((point, index) => { const [x, y] = project(point.lat, point.lng); return <circle key={`${point.lat}-${point.lng}-${index}`} cx={x} cy={y} r="5" fill="#f5b86a" stroke="#111827" strokeWidth="2" />; })}{current && <><circle cx={current[0]} cy={current[1]} r="18" fill="rgba(65, 220, 142, .18)" stroke="#4ade80" strokeWidth="2" /><circle cx={current[0]} cy={current[1]} r="7" fill="#4ade80" stroke="#07101e" strokeWidth="2" /></>}</svg></div><div className="map-legend"><span><i className="legend-route" /> Delivery route</span><span><i className="legend-current" /> Simulated package position</span><span><MapPin size={13} /> No physical flight control</span></div></section>;
}
