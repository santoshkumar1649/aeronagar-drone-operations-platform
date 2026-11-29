import { useState } from "react";
import { Cpu, Image as ImageIcon, ScanSearch, Upload } from "lucide-react";
import { api } from "../api/client";

function sevBadge(sev) {
  return {
    CRITICAL: "badge-red",
    HIGH: "badge-amber",
    MEDIUM: "badge-blue",
    LOW: "badge-green",
  }[sev] || "badge-slate";
}

export default function AiInspectionLab({ inspections, samples, zones, onRefresh }) {
  const [selectedFile, setSelectedFile] = useState(null);
  const [zoneId, setZoneId] = useState("Z-SAR-02");
  const [assetName, setAssetName] = useState("Seed Access Culvert Expansion Joint");
  const [mode, setMode] = useState("AUTO");
  const [activeResult, setActiveResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const handleUploadAnalyze = async (e) => {
    e.preventDefault();
    if (!selectedFile) {
      setError("Please select an aerial image file first.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      const fd = new FormData();
      fd.append("file", selectedFile);
      fd.append("zone_id", zoneId);
      fd.append("asset_name", assetName);
      fd.append("inspection_mode", mode);
      const res = await api.analyzeUpload(fd);
      setActiveResult(res);
      await onRefresh();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleRunSample = async (sample) => {
    setBusy(true);
    setError("");
    try {
      const res = await api.analyzeSample(sample.filename, {
        zone_id: sample.zone_id,
        asset_name: sample.asset_name,
        latitude: sample.latitude || 16.5131,
        longitude: sample.longitude || 80.5165,
      });
      setActiveResult(res);
      await onRefresh();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleTriage = async (code, status) => {
    try {
      await api.updateInspectionStatus(code, status);
      await onRefresh();
    } catch (err) {
      setError(err.message);
    }
  };

  const latestAnnotated = activeResult || inspections.find((i) => i.annotated_url);

  return (
    <>
      {error && <div className="alert-banner alert-error">{error}</div>}

      <div className="grid-equal">
        <div className="card">
          <div className="card-header">
            <h3>
              <Upload size={17} color="#38bdf8" /> Upload Drone Capture for AI Defect Detection
            </h3>
          </div>
          <form onSubmit={handleUploadAnalyze} style={{ display: "flex", flexDirection: "column", gap: 12 }}>
            <div className="form-grid">
              <div className="field">
                <label>Aerial Image (PNG / JPG / WEBP)</label>
                <input type="file" accept="image/*" onChange={(e) => setSelectedFile(e.target.files?.[0] || null)} />
              </div>
              <div className="field">
                <label>Amaravati Zone</label>
                <select value={zoneId} onChange={(e) => setZoneId(e.target.value)}>
                  {(zones?.features || []).map((z) => (
                    <option key={z.properties.zone_id} value={z.properties.zone_id}>
                      {z.properties.zone_id} — {z.properties.name}
                    </option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label>Asset / Structure Name</label>
                <input value={assetName} onChange={(e) => setAssetName(e.target.value)} required />
              </div>
              <div className="field">
                <label>AI Detection Mode</label>
                <select value={mode} onChange={(e) => setMode(e.target.value)}>
                  <option value="AUTO">Auto-Detect Anomaly</option>
                  <option value="SURFACE_CRACK">Surface Crack Focus</option>
                  <option value="WATERLOGGING_EROSION">Waterlogging / Erosion Focus</option>
                  <option value="THERMAL_HOTSPOT">Thermal Hotspot Focus</option>
                  <option value="SCAFFOLD_ANOMALY">Scaffold / Safety Focus</option>
                </select>
              </div>
            </div>
            <div>
              <button type="submit" className="btn btn-primary" disabled={busy}>
                <Cpu size={15} /> {busy ? "Analyzing Aerial Frame..." : "Run AI Inspection"}
              </button>
            </div>
          </form>

          <div style={{ borderTop: "1px solid var(--border)", paddingTop: 12 }}>
            <div className="muted" style={{ marginBottom: 8 }}>
              Or test immediately with built-in Amaravati sample drone frames:
            </div>
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
              {samples.map((s) => (
                <button
                  key={s.filename}
                  type="button"
                  className="btn btn-sm"
                  disabled={busy}
                  onClick={() => handleRunSample(s)}
                >
                  <ScanSearch size={13} /> {s.asset_name}
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <h3>
              <ImageIcon size={17} color="#22c55e" /> Annotated Detection Output
            </h3>
            {latestAnnotated && (
              <span className={`badge ${sevBadge(latestAnnotated.severity)}`}>
                {latestAnnotated.defect_type} · {latestAnnotated.severity} ({Math.round(latestAnnotated.confidence * 100)}%)
              </span>
            )}
          </div>
          {latestAnnotated?.annotated_url ? (
            <>
              <div className="image-compare">
                <div className="image-box">
                  <span className="muted">Raw Aerial Capture</span>
                  <img src={latestAnnotated.image_url} alt="Raw aerial drone capture" />
                </div>
                <div className="image-box">
                  <span className="muted">AI Bounding-Box Overlay</span>
                  <img src={latestAnnotated.annotated_url} alt="AI annotated defect frame" />
                </div>
              </div>
              <div style={{ fontSize: "0.84rem", lineHeight: 1.5 }}>
                <strong>Finding:</strong> {latestAnnotated.summary}
                <br />
                <strong>Recommended Action:</strong> {latestAnnotated.recommended_action}
              </div>
            </>
          ) : (
            <div className="muted">
              Select a sample Amaravati aerial frame or upload an image to view side-by-side AI bounding-box annotations.
            </div>
          )}
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <h3>Aerial Inspection Triage Log ({inspections.length})</h3>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>ID</th>
                <th>Asset &amp; Summary</th>
                <th>Zone</th>
                <th>Defect Type</th>
                <th>Confidence</th>
                <th>Severity</th>
                <th>Status</th>
                <th>Triage</th>
              </tr>
            </thead>
            <tbody>
              {inspections.map((insp) => (
                <tr key={insp.inspection_code}>
                  <td className="mono">{insp.inspection_code}</td>
                  <td>
                    <strong>{insp.asset_name}</strong>
                    <div className="muted">{insp.summary}</div>
                  </td>
                  <td className="mono">{insp.zone_id}</td>
                  <td className="mono">{insp.defect_type}</td>
                  <td className="mono">{Math.round(insp.confidence * 100)}%</td>
                  <td>
                    <span className={`badge ${sevBadge(insp.severity)}`}>{insp.severity}</span>
                  </td>
                  <td>
                    <span className="badge badge-slate">{insp.status}</span>
                  </td>
                  <td>
                    <div style={{ display: "flex", gap: 6 }}>
                      {insp.annotated_url && (
                        <button className="btn btn-sm" onClick={() => setActiveResult(insp)}>
                          View
                        </button>
                      )}
                      {insp.status !== "RESOLVED" && (
                        <button className="btn btn-sm" onClick={() => handleTriage(insp.inspection_code, "RESOLVED")}>
                          Resolve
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
    </>
  );
}
