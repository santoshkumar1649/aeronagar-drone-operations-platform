import { NavLink, useLocation } from "react-router-dom";
import { Activity, AlertTriangle, Bell, BarChart3, Building2, ImageUp, LayoutDashboard, Package, Plane, RefreshCw, ShieldCheck, Target } from "lucide-react";

const links = [["/dashboard", "Dashboard", LayoutDashboard], ["/drones", "Drone Fleet", Plane], ["/missions", "Missions", Target], ["/airspace", "Airspace Safety", ShieldCheck], ["/deliveries", "Medicine Delivery", Package], ["/construction", "Construction", Building2], ["/inspections", "AI Image Analysis", ImageUp], ["/boundaries", "Boundary Review", AlertTriangle], ["/reports", "Reports", BarChart3], ["/alerts", "Alerts", Bell]];

export default function OperationsShell({ children, onRefresh }) {
  const location = useLocation();
  const title = links.find(([path]) => path === location.pathname)?.[1] || "Operations Dashboard";
  return <div className="ops-shell"><aside className="ops-sidebar"><div className="ops-brand"><div className="brand-badge"><Activity size={20} /></div><div><strong>AeroNagar</strong><span>AMARAVATI OPS</span></div></div><div className="sidebar-section-label">Operations</div><nav>{links.map(([path, label, Icon]) => <NavLink key={path} to={path} className={({ isActive }) => `ops-nav ${isActive ? "active" : ""}`}><Icon size={18} /><span>{label}</span></NavLink>)}</nav><div className="ops-sidebar-footer"><span className="pulse-dot" /> System operational<div>Database records · telemetry simulated</div></div></aside><div className="ops-main"><header className="ops-header"><div><div className="eyebrow">AMARAVATI CAPITAL REGION / COMMAND CENTER</div><h1>{title}</h1></div><div className="header-actions"><span className="live-pill"><span className="pulse-dot" /> API Connected</span><button className="btn" onClick={onRefresh}><RefreshCw size={15} /> Refresh</button></div></header><main className="ops-content">{children}</main></div></div>;
}
