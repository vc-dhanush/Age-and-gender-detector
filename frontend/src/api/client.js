const API_URL = (import.meta.env.VITE_API_URL || "").replace(/\/$/, "");
const DEMO_MODE = String(import.meta.env.VITE_DEMO_MODE).toLowerCase() === "true";

export function isDemoModeEnabled() {
  return DEMO_MODE;
}

export function getApiUrl() {
  return API_URL;
}

export function mapApiError(errorPayload, status) {
  if (!navigator.onLine) {
    return {
      code: "backend_unavailable",
      message: "Analysis backend unavailable. Check your network connection.",
    };
  }

  if (errorPayload?.error && errorPayload?.message) {
    return {
      code: errorPayload.error,
      message: errorPayload.message,
    };
  }

  if (status === 415) {
    return {
      code: "unsupported_format",
      message: "Unsupported image format. Upload PNG, JPEG, or TIFF.",
    };
  }

  if (status === 422) {
    return {
      code: "empty_segmentation",
      message: "No cells were detected in this image.",
    };
  }

  if (status === 504) {
    return {
      code: "timeout",
      message: "Analysis timed out. Try a smaller image or retry later.",
    };
  }

  if (status >= 500) {
    return {
      code: "server_error",
      message: "Analysis failed due to a server error.",
    };
  }

  return {
    code: "analysis_failed",
    message: "Analysis failed. Please try another image.",
  };
}

export async function analyzeImageLive(file, signal) {
  if (!API_URL) {
    throw {
      code: "backend_unavailable",
      message: "Analysis backend unavailable. Configure VITE_API_URL or switch to Demo Mode.",
    };
  }

  const formData = new FormData();
  formData.append("image", file);

  let response;
  try {
    response = await fetch(`${API_URL}/api/analyze`, {
      method: "POST",
      body: formData,
      signal,
    });
  } catch (error) {
    if (error?.name === "AbortError") {
      throw {
        code: "timeout",
        message: "Analysis timed out.",
      };
    }
    throw {
      code: "backend_unavailable",
      message: "Analysis backend unavailable",
    };
  }

  let payload = null;
  try {
    payload = await response.json();
  } catch {
    payload = null;
  }

  if (!response.ok) {
    throw mapApiError(payload, response.status);
  }

  return payload;
}

export async function checkBackendHealth() {
  if (!API_URL) {
    return false;
  }

  try {
    const response = await fetch(`${API_URL}/health`, { method: "GET" });
    return response.ok;
  } catch {
    return false;
  }
}
