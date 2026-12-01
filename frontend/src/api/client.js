/**
 * Shared REST API client for communicating with the FastAPI backend.
 * In production on Vercel, set VITE_API_BASE_URL to your deployed FastAPI HTTPS URL.
 */
const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api/v1";

async function parseJsonResponse(response) {
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail =
      data.detail || data.message || `Request failed with status ${response.status}`;
    throw new Error(detail);
  }
  return data;
}

export async function checkHealth() {
  const response = await fetch(`${API_BASE_URL}/health`);
  return parseJsonResponse(response);
}

export async function analyzeSingleResume({
  provider,
  apiKey,
  resumeFile,
  jobDescription,
}) {
  const formData = new FormData();
  formData.append("provider", provider);
  formData.append("job_description", jobDescription);
  if (resumeFile) {
    formData.append("resume_file", resumeFile);
  }

  const response = await fetch(`${API_BASE_URL}/analyze`, {
    method: "POST",
    headers: apiKey ? { "X-LLM-API-Key": apiKey } : {},
    body: formData,
  });
  return parseJsonResponse(response);
}

export async function runBulkScreening({
  provider,
  apiKey,
  resumeFiles,
  jobDescription,
}) {
  const formData = new FormData();
  formData.append("provider", provider);
  formData.append("job_description", jobDescription);
  for (const file of resumeFiles) {
    formData.append("resumes", file);
  }

  const response = await fetch(`${API_BASE_URL}/bulk-screen`, {
    method: "POST",
    headers: apiKey ? { "X-LLM-API-Key": apiKey } : {},
    body: formData,
  });
  return parseJsonResponse(response);
}

export async function getSessionReport(sessionId) {
  const response = await fetch(`${API_BASE_URL}/sessions/${encodeURIComponent(sessionId)}`);
  return parseJsonResponse(response);
}

export async function deleteSession(sessionId) {
  const response = await fetch(`${API_BASE_URL}/sessions/${encodeURIComponent(sessionId)}`, {
    method: "DELETE",
  });
  return parseJsonResponse(response);
}
