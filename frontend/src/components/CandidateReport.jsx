/**
 * Reusable report view shared by Individual Analysis and Bulk Screening drill-down.
 * Renders backend-calculated scores and evidence without duplicating scoring logic.
 */

const STATUS_CLASS_MAP = {
  Found: "badge-found",
  "Needs verification": "badge-verify",
  "Not evidenced": "badge-missing",
  "Insufficient evidence": "badge-insufficient",
  "Extraction error": "badge-error",
};

export default function CandidateReport({ report }) {
  if (!report) {
    return null;
  }

  const { score, highlights, assessments = [], improvement_suggestions = [] } = report;
  const missingItems = assessments.filter(
    (item) =>
      item.status === "Not evidenced" ||
      item.status === "Insufficient evidence" ||
      item.status === "Needs verification"
  );

  return (
    <div className="report-stack">
      {/* Score Summary Card */}
      <section className="card">
        <div className="report-header">
          <div>
            <h2>{report.filename}</h2>
            <p className="muted">
              Pages: {report.page_count ?? "N/A"} | OCR Fallback:{" "}
              {report.ocr_used ? "Used" : "Not needed"} | Status:{" "}
              <code>{report.processing_status}</code>
            </p>
          </div>

          <div className="score-pill-box">
            {score?.is_score_available ? (
              <>
                <div className="score-number">{score.total_score.toFixed(1)}%</div>
                <div className="score-caption">Compatibility Estimate</div>
              </>
            ) : (
              <>
                <div className="score-unavailable">Score Unavailable</div>
                <div className="score-caption">
                  {score?.unavailable_reason || "Insufficient reliable evidence"}
                </div>
              </>
            )}
          </div>
        </div>

        <p className="disclaimer-note">
          {score?.label ||
            "Project-defined compatibility estimate, not an official universal ATS score. Human review required."}
        </p>

        {/* Category Breakdown Bars */}
        {score?.is_score_available && Array.isArray(score.categories) && (
          <div className="breakdown-list">
            <h3>Category-Wise Breakdown</h3>
            {score.categories.map((cat) => {
              const fillPct =
                cat.weight_pct > 0
                  ? Math.min(100, Math.round((cat.earned_pct / cat.weight_pct) * 100))
                  : 0;
              return (
                <div key={cat.name} className="breakdown-item">
                  <div className="breakdown-label-row">
                    <span>
                      {cat.name} <span className="muted">(Weight {cat.weight_pct}%)</span>
                    </span>
                    <strong>
                      {cat.earned_pct.toFixed(1)} / {cat.weight_pct}
                    </strong>
                  </div>
                  <div className="progress-track">
                    <div className="progress-fill" style={{ width: `${fillPct}%` }} />
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </section>

      {/* Alignment Summary Cards */}
      {highlights && (
        <section className="summary-grid">
          <div className="card">
            <h3>Skills Matching</h3>
            <p>{highlights.skills_summary}</p>
          </div>
          <div className="card">
            <h3>Experience Alignment</h3>
            <p>{highlights.experience_summary}</p>
          </div>
          <div className="card">
            <h3>Education Alignment</h3>
            <p>{highlights.education_summary}</p>
          </div>
          <div className="card">
            <h3>Missing or Verification Needed ({missingItems.length})</h3>
            {missingItems.length === 0 ? (
              <p className="muted">All parsed requirements have explicit evidence.</p>
            ) : (
              <ul className="compact-list">
                {missingItems.map((item, idx) => (
                  <li key={`${item.requirement}-${idx}`}>
                    <strong>{item.status}:</strong> {item.requirement}
                  </li>
                ))}
              </ul>
            )}
          </div>
        </section>
      )}

      {/* Requirement-by-Requirement Evidence Excerpts */}
      <section className="card">
        <h3>Requirement Evidence &amp; Verification</h3>
        {assessments.length === 0 ? (
          <p className="muted">No requirement assessments available.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Requirement</th>
                  <th>Priority</th>
                  <th>Status</th>
                  <th>Source</th>
                  <th>Supporting Evidence &amp; Explanation</th>
                </tr>
              </thead>
              <tbody>
                {assessments.map((item, idx) => {
                  const badgeClass = STATUS_CLASS_MAP[item.status] || "badge-missing";
                  return (
                    <tr key={`${item.requirement}-${idx}`}>
                      <td>{item.requirement}</td>
                      <td>{item.priority || "—"}</td>
                      <td>
                        <span className={`badge ${badgeClass}`}>{item.status}</span>
                      </td>
                      <td>
                        {item.source_page
                          ? `Page ${item.source_page}${
                              item.source_section ? ` (${item.source_section})` : ""
                            }`
                          : "—"}
                      </td>
                      <td>
                        {item.evidence_snippet ? (
                          <blockquote className="evidence-quote">
                            “{item.evidence_snippet}”
                          </blockquote>
                        ) : (
                          <span className="muted">No supporting quote in resume</span>
                        )}
                        {item.explanation && (
                          <div className="explanation-text">{item.explanation}</div>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* Improvement Suggestions */}
      <section className="card">
        <h3>Improvement Suggestions</h3>
        {improvement_suggestions.length === 0 ? (
          <p className="muted">No improvement suggestions generated.</p>
        ) : (
          <ul className="compact-list">
            {improvement_suggestions.map((tip, idx) => (
              <li key={idx}>{tip}</li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
