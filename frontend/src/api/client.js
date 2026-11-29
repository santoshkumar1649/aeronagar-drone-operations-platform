const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api/v1";

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, options);
  const contentType = res.headers.get("content-type") || "";
  const data = contentType.includes("application/json") ? await res.json() : await res.text();
  if (!res.ok) {
    const detail = data?.detail;
    const message =
      typeof detail === "string"
        ? detail
        : detail?.message || `Request failed with status ${res.status}`;
    const err = new Error(message);
    err.payload = data;
    throw err;
  }
  return data;
}

export const api = {
  getOverview: () => request("/analytics/overview"),
  getDrones: () => request("/drones"),
  createDrone: (body) =>
    request("/drones", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  updateDrone: (code, body) =>
    request(`/drones/${code}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  getMissions: () => request("/missions"),
  createMission: (body) =>
    request("/missions", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  updateMissionStatus: (code, status) =>
    request(`/missions/${code}/status`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status }),
    }),
  getZones: () => request("/gis/zones"),
  getGeofences: () => request("/gis/geofences"),
  checkCorridor: (body) =>
    request("/gis/check-corridor", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  getInspections: () => request("/inspections"),
  getInspectionSamples: () => request("/inspections/samples"),
  analyzeSample: (filename, params = {}) => {
    const qs = new URLSearchParams(params).toString();
    return request(`/inspections/analyze-sample/${encodeURIComponent(filename)}?${qs}`, {
      method: "POST",
    });
  },
  analyzeUpload: (formData) =>
    request("/inspections/analyze", {
      method: "POST",
      body: formData,
    }),
  updateInspectionStatus: (code, status) =>
    request(`/inspections/${code}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status }),
    }),
  getConstructionSites: () => request("/construction"),
  updateConstructionSite: (code, body) =>
    request(`/construction/${code}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  getSafetyAlerts: () => request("/safety/alerts"),
  createSafetyAlert: (body) =>
    request("/safety/alerts", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  resolveSafetyAlert: (code) =>
    request(`/safety/alerts/${code}/resolve`, {
      method: "PATCH",
    }),
};
