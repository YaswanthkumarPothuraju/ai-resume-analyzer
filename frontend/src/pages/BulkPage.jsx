import { useState } from "react";
import { deleteSession, runBulkScreening } from "../api/client.js";
import CandidateReport from "../components/CandidateReport.jsx";
import { SAMPLE_BULK_RESPONSE } from "../data/sampleResponses.js";

/**
 * HR Bulk Screening dashboard (10-20 PDFs against 1 JD).
 * Keeps ranked assessable candidates separate from insufficient-evidence/failed files,
 * and never performs automatic rejection.
 */
export default function BulkPage() {
  const [provider, setProvider] = useState("gemini");
  const [apiKey, setApiKey] = useState("");
  const [resumeFiles, setResumeFiles] = useState([]);
  const [jobDescription, setJobDescription] = useState("");
  const [statusMessage, setStatusMessage] = useState("");
  const [errorMessage, setErrorMessage] = useState("");
  const [bulkResult, setBulkResult] = useState(null);
  const [selectedCandidate, setSelectedCandidate] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setErrorMessage("");
    setStatusMessage("");
    setSelectedCandidate(null);

    if (resumeFiles.length === 0) {
      setErrorMessage("Please upload at least one PDF resume (up to 20).");
      return;
    }
    if (resumeFiles.length > 20) {
      setErrorMessage("Version 1 supports up to 20 resumes per bulk session.");
      return;
    }
    if (!jobDescription.trim()) {
      setErrorMessage("Please paste a job description.");
      return;
    }

    setSubmitting(true);
    setStatusMessage(`Processing ${resumeFiles.length} resume(s) independently...`);

    try {
      const result = await runBulkScreening({
        provider,
        apiKey,
        resumeFiles,
        jobDescription,
      });
      setBulkResult(result);
      setStatusMessage("Bulk screening complete.");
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
      "Showing static bulk screening preview (3 candidates: 2 scored, 2 unassessed/failed examples)."
    );
    setBulkResult(SAMPLE_BULK_RESPONSE);
    setSelectedCandidate(SAMPLE_BULK_RESPONSE.ranked_candidates[0]);
  }

  async function handleDeleteSession() {
    if (!bulkResult?.session_id) return;
    if (bulkResult.session_id.startsWith("sample-")) {
      setBulkResult(null);
      setSelectedCandidate(null);
      setStatusMessage("Cleared sample preview.");
      return;
    }
    try {
      await deleteSession(bulkResult.session_id);
      setBulkResult(null);
      setSelectedCandidate(null);
      setStatusMessage("Bulk session, files, DB records, and vectors deleted.");
    } catch (error) {
      setErrorMessage(error.message);
    }
  }

  const ranked = bulkResult?.ranked_candidates || [];
  const unassessed = bulkResult?.unassessed_candidates || [];

  return (
    <>
      <section className="card">
        <h2>HR Bulk Screening Batch (10–20 Resumes)</h2>
        <p className="muted">
          The Job Description is parsed once, and each resume is processed independently. Failed files never halt the batch, and no candidate is auto-rejected.
        </p>

        <form onSubmit={handleSubmit} className="form-grid">
          <div className="form-group">
            <label htmlFor="bulk-provider">LLM Provider</label>
            <select
              id="bulk-provider"
              value={provider}
              onChange={(e) => setProvider(e.target.value)}
            >
              <option value="gemini">Google Gemini (BYOK)</option>
            </select>
          </div>

          <div className="form-group">
            <label htmlFor="bulk-api-key">Your API Key (BYOK)</label>
            <input
              id="bulk-api-key"
              type="password"
              value={apiKey}
              onChange={(e) => setApiKey(e.target.value)}
              placeholder="Enter your Gemini API key"
              autoComplete="off"
            />
          </div>

          <div className="form-group full-width">
            <label htmlFor="bulk-resumes">Upload Resumes (up to 20 PDFs)</label>
            <input
              id="bulk-resumes"
              type="file"
              accept=".pdf,application/pdf"
              multiple
              onChange={(e) => setResumeFiles(Array.from(e.target.files || []))}
            />
            {resumeFiles.length > 0 && (
              <div className="file-chip-list">
                {resumeFiles.map((file) => (
                  <span key={file.name} className="file-chip">
                    {file.name} ({(file.size / 1024).toFixed(0)} KB)
                  </span>
                ))}
              </div>
            )}
          </div>

          <div className="form-group full-width">
            <label htmlFor="bulk-jd">Job Description (Parsed Once for the Batch)</label>
            <textarea
              id="bulk-jd"
              rows="6"
              value={jobDescription}
              onChange={(e) => setJobDescription(e.target.value)}
              placeholder="Paste the job description here..."
            />
          </div>

          <div className="full-width action-row">
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? "Screening..." : "Start Bulk Screening"}
            </button>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={handleLoadSample}
            >
              Load Sample Bulk Preview
            </button>
            {bulkResult && (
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

      {bulkResult && (
        <>
          {/* Ranked Assessable Candidates */}
          <section className="card">
            <h3>
              Ranked Assessable Candidates ({ranked.length}) —{" "}
              <span className="muted">{bulkResult.job_title}</span>
            </h3>
            <p className="disclaimer-note">
              Ranked by project-defined compatibility estimate for human review only.
            </p>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Rank</th>
                    <th>Candidate File</th>
                    <th>Score</th>
                    <th>Skills</th>
                    <th>Experience</th>
                    <th>Education</th>
                    <th>Evidence Found</th>
                    <th>Report</th>
                  </tr>
                </thead>
                <tbody>
                  {ranked.map((cand, index) => {
                    const foundCount = (cand.assessments || []).filter(
                      (a) => a.status === "Found"
                    ).length;
                    const totalReqs = (cand.assessments || []).length;
                    const categories = cand.score?.categories || [];
                    const getCat = (prefix) => {
                      const found = categories.find((c) => c.name.startsWith(prefix));
                      return found
                        ? `${found.earned_pct.toFixed(1)}/${found.weight_pct}`
                        : "—";
                    };
                    return (
                      <tr key={cand.candidate_id}>
                        <td>#{index + 1}</td>
                        <td>
                          <strong>{cand.filename}</strong>
                          {cand.ocr_used && <span className="tag-ocr">OCR</span>}
                        </td>
                        <td>
                          <strong>{cand.score?.total_score?.toFixed(1)}%</strong>
                        </td>
                        <td>{getCat("Skills")}</td>
                        <td>{getCat("Experience")}</td>
                        <td>{getCat("Education")}</td>
                        <td>
                          {foundCount} / {totalReqs}
                        </td>
                        <td>
                          <button
                            type="button"
                            className="btn btn-secondary btn-sm"
                            onClick={() => setSelectedCandidate(cand)}
                          >
                            View Report
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </section>

          {/* Separated Unassessed / Failed Candidates */}
          <section className="card">
            <h3>Unassessed / Insufficient-Evidence / Failed Resumes ({unassessed.length})</h3>
            <p className="muted">
              Kept separate so missing data or PDF extraction failures are never confused with low scores.
            </p>
            {unassessed.length === 0 ? (
              <p className="muted">All uploaded resumes were assessable.</p>
            ) : (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Candidate File</th>
                      <th>Processing Status</th>
                      <th>Reason</th>
                    </tr>
                  </thead>
                  <tbody>
                    {unassessed.map((item) => (
                      <tr key={item.candidate_id}>
                        <td>{item.filename}</td>
                        <td>
                          <span
                            className={`badge ${
                              item.processing_status === "extraction_error"
                                ? "badge-error"
                                : "badge-insufficient"
                            }`}
                          >
                            {item.processing_status}
                          </span>
                        </td>
                        <td>{item.reason}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>

          {/* Selected Candidate Drill-Down */}
          {selectedCandidate && (
            <div className="drilldown-section">
              <div className="drilldown-banner">
                <strong>Inspecting Candidate Report:</strong> {selectedCandidate.filename}
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  onClick={() => setSelectedCandidate(null)}
                >
                  Close Report
                </button>
              </div>
              <CandidateReport report={selectedCandidate} />
            </div>
          )}
        </>
      )}
    </>
  );
}
