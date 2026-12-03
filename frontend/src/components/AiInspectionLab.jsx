import { useEffect, useState } from "react";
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
  const [previewUrl, setPreviewUrl] = useState("");
  const [engineStatus, setEngineStatus] = useState(null);
  const [damageStatus, setDamageStatus] = useState(null);

  useEffect(() => {
    api.getInspectionEngineStatus().then((status) => { setEngineStatus(status); setDamageStatus(status.damage_inspection || null); }).catch(() => { setEngineStatus(null); setDamageStatus(null); });
  }, []);

  const handleFileChange = (e) => {
    const file = e.target.files?.[0] || null;
    if (!file) {
      setSelectedFile(null);
      setPreviewUrl("");
      return;
    }
    if (!file.type.startsWith("image/") || file.size > 10 * 1024 * 1024) {
      setSelectedFile(null);
      setPreviewUrl("");
      setError("Choose a readable image up to 10 MB.");
      return;
    }
    setError("");
    setSelectedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
  };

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
      setEngineStatus((current) => ({ ...(current || {}), status: res.engine_status, detail: res.weight_identifier }));
      if (res.metrics?.damage_model_status) setDamageStatus((current) => ({ ...(current || {}), status: res.metrics.damage_model_status, model_name: res.metrics.damage_model_name }));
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
        inspection_mode: mode,
      });
      setActiveResult(res);
      setEngineStatus((current) => ({ ...(current || {}), status: res.engine_status, detail: res.weight_identifier }));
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
                <input type="file" accept="image/png,image/jpeg,image/webp,image/bmp" onChange={handleFileChange} />
                {previewUrl && <img src={previewUrl} alt="Selected aerial preview" style={{ marginTop: 8, maxHeight: 120, maxWidth: "100%", borderRadius: 6 }} />}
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
                  <option value="AUTO">General Object Detection (YOLO26)</option>
                  <option value="INFRASTRUCTURE_DAMAGE">Infrastructure Damage Inspection</option>
                </select>
              </div>
            </div>
            {engineStatus && mode !== "INFRASTRUCTURE_DAMAGE" && (
              <div className={`alert-banner ${engineStatus.status === "YOLO26 READY" ? "alert-success" : "alert-error"}`}>
                Engine: <strong>{engineStatus.status}</strong>{engineStatus.detail ? ` · ${engineStatus.detail}` : ""}
              </div>
            )}
            {damageStatus && mode === "INFRASTRUCTURE_DAMAGE" && <div className={`alert-banner ${damageStatus.status === "READY" ? "alert-success" : "alert-error"}`}>Damage model: <strong>{damageStatus.status}</strong>{damageStatus.detail ? ` · ${damageStatus.detail}` : ""}<br /><span className="muted">Damage inspection never falls back to general YOLO26 or Pillow heuristics.</span></div>}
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
              <span style={{ display: latestAnnotated.metrics?.inspection_mode === "INFRASTRUCTURE_DAMAGE" ? "none" : undefined }} className={`badge ${sevBadge(latestAnnotated.severity)}`}>
                {latestAnnotated.metrics?.result_state || latestAnnotated.defect_type} · {latestAnnotated.severity === "NOT_ASSESSED" ? "Human review required" : `${latestAnnotated.severity} (${Math.round(latestAnnotated.confidence * 100)}%)`}
              </span>
            )}
          </div>
          {latestAnnotated?.metrics?.inspection_mode === "INFRASTRUCTURE_DAMAGE" && <div className="alert-banner alert-info"><strong>{latestAnnotated.metrics?.result_state || latestAnnotated.defect_type}</strong><br />{latestAnnotated.summary}<br /><span className="muted">Damage candidate output requires human review and does not certify infrastructure safety.</span></div>}
          {latestAnnotated?.metrics?.result_state === "DAMAGE_MODEL_UNAVAILABLE" ? (
            <div className="empty-state">The configured damage model is unavailable. No damage analysis was run.</div>
          ) : latestAnnotated?.annotated_url ? (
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
                {latestAnnotated.metrics?.inspection_mode === "INFRASTRUCTURE_DAMAGE" && <div className="muted" style={{ marginBottom: 8 }}>Supported damage classes: {(latestAnnotated.metrics?.supported_classes || []).join(", ") || "Reported only by the configured damage model"}</div>}
                <div className="muted" style={{ marginBottom: 8 }}>
                  Model: {latestAnnotated.metrics?.model || "Unspecified"} · Engine: {latestAnnotated.metrics?.inference_engine || "Unspecified"}
                </div>
                <div className="muted" style={{ marginBottom: 8 }}>
                  Status: {latestAnnotated.engine_status || "Unspecified"} · Detections: {latestAnnotated.total_detection_count ?? latestAnnotated.detections?.length ?? 0} · Time: {latestAnnotated.processing_time_ms ?? "—"} ms
                </div>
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

      {latestAnnotated?.detections?.length > 0 && (
        <div className="card">
          <div className="card-header"><h3>{latestAnnotated.metrics?.inspection_mode === "INFRASTRUCTURE_DAMAGE" ? "Detected Damage Candidates" : "Detected Objects"}</h3></div>
          <div className="table-wrap">
            <table>
              <thead><tr><th>Class</th><th>Confidence</th><th>Bounding box (x1, y1, x2, y2)</th></tr></thead>
              <tbody>{latestAnnotated.detections.map((det, index) => (
                <tr key={`${det.class_id ?? det.label}-${index}`}>
                  <td>{det.class_name || det.label}</td>
                  <td className="mono">{Math.round((det.confidence || 0) * 100)}%</td>
                  <td className="mono">{(det.bbox || []).map((value) => Math.round(value * 100) / 100).join(", ")}</td>
                </tr>
              ))}</tbody>
            </table>
          </div>
        </div>
      )}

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
                  <td className="mono">{insp.severity === "NOT_ASSESSED" ? "N/A" : `${Math.round(insp.confidence * 100)}%`}</td>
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
