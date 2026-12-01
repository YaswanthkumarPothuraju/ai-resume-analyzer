import { useState } from "react";
import { analyzeSingleResume, deleteSession } from "../api/client.js";
import CandidateReport from "../components/CandidateReport.jsx";
import { SAMPLE_INDIVIDUAL_REPORT } from "../data/sampleResponses.js";

/**
 * Individual Resume Analysis page.
 * Collects provider, BYOK API key, single PDF resume, and job description,
 * sends them to FastAPI, and renders the structured compatibility report.
 */
export default function IndividualPage() {
  const [provider, setProvider] = useState("gemini");
  const [apiKey, setApiKey] = useState("");
  const [resumeFile, setResumeFile] = useState(null);
  const [jobDescription, setJobDescription] = useState("");
  const [statusMessage, setStatusMessage] = useState("");
  const [errorMessage, setErrorMessage] = useState("");
  const [report, setReport] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setErrorMessage("");
    setStatusMessage("");

    if (!resumeFile) {
      setErrorMessage("Please select a PDF resume file.");
      return;
    }
    if (!jobDescription.trim()) {
      setErrorMessage("Please paste a job description.");
      return;
    }

    setSubmitting(true);
    setStatusMessage("Uploading PDF and running backend analysis...");

    try {
      const result = await analyzeSingleResume({
        provider,
        apiKey,
        resumeFile,
        jobDescription,
      });
      setReport(result);
      setStatusMessage("Analysis complete.");
    } catch (error) {
      setStatusMessage("");
      setErrorMessage(error.message);
    } finally {
      setSubmitting(false);
    }
  }

  function handleLoadSample() {
    setErrorMessage("");
    setStatusMessage(
      "Showing static UI preview data (backend pipeline will supply real results in Phases 6–15)."
    );
    setReport(SAMPLE_INDIVIDUAL_REPORT);
  }

  async function handleDeleteSession() {
    if (!report?.session_id) return;
    if (report.session_id.startsWith("sample-")) {
      setReport(null);
      setStatusMessage("Cleared sample preview.");
      return;
    }
    try {
      await deleteSession(report.session_id);
      setReport(null);
      setStatusMessage("Session, uploaded file, DB rows, and vector chunks deleted.");
    } catch (error) {
      setErrorMessage(error.message);
    }
  }

  return (
    <>
      <section className="card">
        <h2>Individual Resume Analysis</h2>
        <p className="muted">
          Upload a single-column PDF resume and job description. Your API key is held in memory only for the request and never saved.
        </p>

        <form onSubmit={handleSubmit} className="form-grid">
          <div className="form-group">
            <label htmlFor="provider">LLM Provider</label>
            <select
              id="provider"
              value={provider}
              onChange={(e) => setProvider(e.target.value)}
            >
              <option value="gemini">Google Gemini (BYOK)</option>
            </select>
          </div>

          <div className="form-group">
            <label htmlFor="api-key">Your API Key (BYOK)</label>
            <input
              id="api-key"
              type="password"
              value={apiKey}
              onChange={(e) => setApiKey(e.target.value)}
              placeholder="Enter your Gemini API key"
              autoComplete="off"
            />
          </div>

          <div className="form-group full-width">
            <label htmlFor="resume-file">Upload Resume (PDF, max 10 MB)</label>
            <input
              id="resume-file"
              type="file"
              accept=".pdf,application/pdf"
              onChange={(e) => setResumeFile(e.target.files?.[0] || null)}
            />
            {resumeFile && (
              <span className="muted">
                Selected: <strong>{resumeFile.name}</strong> (
                {(resumeFile.size / 1024).toFixed(1)} KB)
              </span>
            )}
          </div>

          <div className="form-group full-width">
            <label htmlFor="job-description">Job Description</label>
            <textarea
              id="job-description"
              rows="6"
              value={jobDescription}
              onChange={(e) => setJobDescription(e.target.value)}
              placeholder="Paste the job description here..."
            />
          </div>

          <div className="full-width action-row">
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? "Analyzing..." : "Analyze Resume"}
            </button>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={handleLoadSample}
            >
              Load Sample Preview
            </button>
            {report && (
              <button
                type="button"
                className="btn btn-danger"
                onClick={handleDeleteSession}
              >
                Delete Session Data
              </button>
            )}
          </div>
        </form>

        {statusMessage && <div className="alert alert-info">{statusMessage}</div>}
        {errorMessage && <div className="alert alert-error">{errorMessage}</div>}
      </section>

      <CandidateReport report={report} />
    </>
  );
}
