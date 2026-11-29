import axios from "axios";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api/v1";
const http = axios.create({ baseURL: API_BASE });
const day2Http = axios.create({ baseURL: import.meta.env.VITE_API_BASE_URL || "/api" });

async function request(path, options = {}) {
  try {
    const response = await http.request({ url: path, ...options });
    return response.data;
  } catch (error) {
    const data = error.response?.data;
    const detail = data?.detail;
    const message =
      typeof detail === "string"
        ? detail
        : detail?.message || error.message || "Request failed";
    const err = new Error(message);
    err.payload = data;
    throw err;
  }
}

export const api = {
  getOverview: () => request("/analytics/overview"),
  getDrones: () => request("/drones"),
  createDrone: (body) =>
    request("/drones", {
      method: "POST",
      data: body,
    }),
  updateDrone: (code, body) =>
    request(`/drones/${code}`, {
      method: "PATCH",
      data: body,
    }),
  getMissions: () => request("/missions"),
  createMission: (body) =>
    request("/missions", {
      method: "POST",
      data: body,
    }),
  updateMissionStatus: (code, status) =>
    request(`/missions/${code}/status`, {
      method: "PATCH",
      data: { status },
    }),
  getZones: () => request("/gis/zones"),
  getGeofences: () => request("/gis/geofences"),
  checkCorridor: (body) =>
    request("/gis/check-corridor", {
      method: "POST",
      data: body,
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
      data: body,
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

async function day2Request(config) {
  try {
    const response = await day2Http.request(config);
    return response.data;
  } catch (error) {
    const detail = error.response?.data?.detail;
    throw new Error(typeof detail === "string" ? detail : error.message || "Request failed");
  }
}

export const operationsApi = {
  getDashboard: () => day2Request({ url: "/dashboard" }),
  getDrones: () => day2Request({ url: "/drones" }),
  getDrone: (id) => day2Request({ url: `/drones/${id}` }),
  createDrone: (body) => day2Request({ url: "/drones", method: "POST", data: body }),
  updateDrone: (id, body) => day2Request({ url: `/drones/${id}`, method: "PUT", data: body }),
  deleteDrone: (id) => day2Request({ url: `/drones/${id}`, method: "DELETE" }),
  getMissions: () => day2Request({ url: "/missions" }),
  createMission: (body) => day2Request({ url: "/missions", method: "POST", data: body }),
  getAlerts: () => day2Request({ url: "/alerts" }),
};
