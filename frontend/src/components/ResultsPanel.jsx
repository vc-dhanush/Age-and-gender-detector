import { useMemo } from "react";

function formatNumber(value) {
  return Number(value).toFixed(2);
}

export default function ResultsPanel({ result, onDownloadCsv, error, onSwitchToDemo }) {
  const chartData = useMemo(() => {
    if (!result?.measurements?.length) {
      return [];
    }
    return result.measurements.slice(0, 12);
  }, [result]);

  if (error) {
    return (
      <section className="panel error-panel">
        <h2>{errorTitle(error.code)}</h2>
        <p>{error.message}</p>
        {error.code === "backend_unavailable" && onSwitchToDemo ? (
          <button type="button" className="secondary" onClick={onSwitchToDemo}>
            Switch to Demo Mode
          </button>
        ) : null}
      </section>
    );
  }

  if (!result) {
    return null;
  }

  return (
    <section className="panel results-panel">
      <div className="results-header">
        <h2>Analysis Results</h2>
        <p>{result.cell_count} cells detected</p>
        <button type="button" onClick={onDownloadCsv}>
          Download CSV
        </button>
      </div>

      <div className="image-grid">
        <ImageCard title="Original microscopy image" src={toImageSrc(result.images.original)} />
        <ImageCard title="Preprocessed image" src={toImageSrc(result.images.preprocessed)} />
        <ImageCard title="Segmentation mask" src={toImageSrc(result.images.mask)} />
        <ImageCard title="Segmentation overlay" src={toImageSrc(result.images.overlay)} />
        <ImageCard title="Cell labels" src={toImageSrc(result.images.labels)} />
      </div>

      <div className="chart-panel">
        <h3>Morphological measurements</h3>
        <div className="bar-chart">
          {chartData.map((cell) => (
            <div key={cell.label} className="bar-row">
              <span>Cell {cell.label}</span>
              <div className="bar-track">
                <div
                  className="bar-fill"
                  style={{ width: `${Math.min(cell.area / 20, 100)}%` }}
                  title={`Area ${formatNumber(cell.area)}`}
                />
              </div>
              <span>{formatNumber(cell.area)} px²</span>
            </div>
          ))}
        </div>
      </div>

      <div className="table-panel">
        <table>
          <thead>
            <tr>
              <th>Label</th>
              <th>Area</th>
              <th>Perimeter</th>
              <th>Circularity</th>
              <th>Mean intensity</th>
            </tr>
          </thead>
          <tbody>
            {result.measurements.map((cell) => (
              <tr key={cell.label}>
                <td>{cell.label}</td>
                <td>{formatNumber(cell.area)}</td>
                <td>{formatNumber(cell.perimeter)}</td>
                <td>{formatNumber(cell.circularity)}</td>
                <td>{formatNumber(cell.mean_intensity)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

function ImageCard({ title, src }) {
  return (
    <figure className="image-card">
      <figcaption>{title}</figcaption>
      <img src={src} alt={title} />
    </figure>
  );
}

function toImageSrc(base64Value) {
  return `data:image/png;base64,${base64Value}`;
}

function errorTitle(code) {
  const titles = {
    backend_unavailable: "Backend unavailable",
    invalid_image: "Invalid image",
    unsupported_format: "Unsupported format",
    analysis_failed: "Analysis failed",
    timeout: "Timeout",
    empty_segmentation: "Empty segmentation",
    server_error: "Server error",
  };
  return titles[code] || "Analysis failed";
}
