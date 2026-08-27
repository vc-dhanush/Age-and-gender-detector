const DEMO_BASE = "/demo/sample";

export async function loadDemoAnalysis() {
  const response = await fetch(`${DEMO_BASE}/results.json`);
  if (!response.ok) {
    throw {
      code: "analysis_failed",
      message: "Demo assets could not be loaded.",
    };
  }

  const payload = await response.json();
  return {
    ...payload,
    demo: true,
    source: "sample-dataset",
  };
}

export function getDemoImageUrl(name) {
  return `${DEMO_BASE}/${name}.png`;
}

export async function loadDemoCsv() {
  const response = await fetch(`${DEMO_BASE}/measurements.csv`);
  if (!response.ok) {
    throw {
      code: "analysis_failed",
      message: "Demo CSV could not be loaded.",
    };
  }
  return response.text();
}
