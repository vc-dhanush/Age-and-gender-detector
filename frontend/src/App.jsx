import { useMemo, useState } from "react";
import {
  analyzeImageLive,
  checkBackendHealth,
  getApiUrl,
  isDemoModeEnabled,
} from "./api/client.js";
import { loadDemoAnalysis, loadDemoCsv } from "./demo/demoAnalysis.js";
import ResultsPanel from "./components/ResultsPanel.jsx";

const ACCEPTED_TYPES = ["image/png", "image/jpeg", "image/tiff", "image/bmp"];

export default function App() {
  const demoModeDefault = isDemoModeEnabled();
  const [demoMode, setDemoMode] = useState(demoModeDefault);
  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [backendHealthy, setBackendHealthy] = useState(null);

  const apiUrl = useMemo(() => getApiUrl(), []);

  async function refreshBackendStatus() {
    const healthy = await checkBackendHealth();
    setBackendHealthy(healthy);
    return healthy;
  }

  function handleFileChange(event) {
    const file = event.target.files?.[0] || null;
    setSelectedFile(file);
    setResult(null);
    setError(null);
    if (previewUrl) {
      URL.revokeObjectURL(previewUrl);
    }
    setPreviewUrl(file ? URL.createObjectURL(file) : "");
  }

  function validateSelectedFile(file) {
    if (!file) {
      return {
        code: "invalid_image",
        message: "Select an image before running analysis.",
      };
    }
    if (!ACCEPTED_TYPES.includes(file.type)) {
      return {
        code: "unsupported_format",
        message: "Unsupported image format. Upload PNG, JPEG, or TIFF.",
      };
    }
    return null;
  }

  async function runSampleDataset() {
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const demoResult = await loadDemoAnalysis();
      setResult(demoResult);
      setPreviewUrl("/demo/sample/original.png");
      setSelectedFile(null);
    } catch (demoError) {
      setError(demoError);
    } finally {
      setLoading(false);
    }
  }

  async function runAnalysis() {
    setLoading(true);
    setError(null);
    setResult(null);

    try {
      if (demoMode) {
        const demoResult = await loadDemoAnalysis();
        setResult(demoResult);
        return;
      }

      const validationError = validateSelectedFile(selectedFile);
      if (validationError) {
        setError(validationError);
        return;
      }

      const controller = new AbortController();
      const timeoutId = window.setTimeout(() => controller.abort(), 120000);
      const liveResult = await analyzeImageLive(selectedFile, controller.signal);
      window.clearTimeout(timeoutId);
      setResult(liveResult);
    } catch (analysisError) {
      setError(analysisError);
    } finally {
      setLoading(false);
    }
  }

  async function downloadCsv() {
    try {
      let csvText = result?.csv;
      if (demoMode || result?.demo) {
        csvText = await loadDemoCsv();
      }
      if (!csvText) {
        setError({
          code: "analysis_failed",
          message: "CSV export is unavailable for this result.",
        });
        return;
      }

      const blob = new Blob([csvText], { type: "text/csv;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = demoMode || result?.demo ? "demo_measurements.csv" : "measurements.csv";
      anchor.click();
      URL.revokeObjectURL(url);
    } catch (downloadError) {
      setError(downloadError);
    }
  }

  async function switchToDemoMode() {
    setDemoMode(true);
    setError(null);
    await runSampleDataset();
  }

  return (
    <div className="app-shell">
      <header className="hero">
        <div>
          <p className="eyebrow">Brightfield Microscopy Cell Analysis</p>
          <h1>Microscopy Cell Analysis Pipeline</h1>
          <p className="subtitle">
            Preprocessing, segmentation, morphological measurements, and CSV export.
          </p>
        </div>
        <div className="mode-badges">
          {demoMode ? <span className="badge demo">DEMO MODE</span> : <span className="badge live">LIVE MODE</span>}
          {apiUrl ? <span className="badge muted">API: {apiUrl}</span> : <span className="badge muted">API not configured</span>}
        </div>
      </header>

      <section className="panel controls-panel">
        <div className="control-row">
          <label className="file-input">
            <span>Upload microscopy image</span>
            <input type="file" accept="image/png,image/jpeg,image/tiff,image/bmp" onChange={handleFileChange} />
          </label>
          <button type="button" className="secondary" onClick={runSampleDataset} disabled={loading}>
            Sample Dataset
          </button>
          <button type="button" onClick={runAnalysis} disabled={loading}>
            {loading ? "Analyzing..." : "Run Analysis"}
          </button>
        </div>

        <div className="control-row secondary-row">
          <label className="toggle">
            <input
              type="checkbox"
              checked={demoMode}
              onChange={(event) => setDemoMode(event.target.checked)}
            />
            Demo Mode (uses bundled precomputed results)
          </label>
          {!demoMode ? (
            <button type="button" className="link-button" onClick={refreshBackendStatus}>
              Check backend
            </button>
          ) : null}
          {backendHealthy === true ? <span className="status ok">Backend reachable</span> : null}
          {backendHealthy === false ? <span className="status bad">Backend unavailable</span> : null}
        </div>

        {previewUrl ? (
          <div className="preview-panel">
            <h3>Selected image preview</h3>
            <img src={previewUrl} alt="Selected microscopy preview" className="preview-image" />
          </div>
        ) : null}

        {demoMode ? (
          <p className="demo-note">
            DEMO MODE: results come from bundled sample assets and precomputed measurements, not live backend inference.
          </p>
        ) : null}
      </section>

      <ResultsPanel
        result={result}
        error={error}
        onDownloadCsv={downloadCsv}
        onSwitchToDemo={switchToDemoMode}
      />
    </div>
  );
}
