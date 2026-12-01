import { useState } from "react";
import { checkHealth } from "./api/client.js";
import IndividualPage from "./pages/IndividualPage.jsx";
import BulkPage from "./pages/BulkPage.jsx";

/**
 * Root application shell managing top navigation and backend health status.
 */
export default function App() {
  const [activeTab, setActiveTab] = useState("individual");
  const [healthMessage, setHealthMessage] = useState(
    "Not checked yet. Start FastAPI on port 8000 and click Check Backend Health."
  );
  const [healthLoading, setHealthLoading] = useState(false);

  async function handleHealthCheck() {
    setHealthLoading(true);
    try {
      const data = await checkHealth();
      setHealthMessage(
        `Connected: ${data.app_name} | status=${data.status} | env=${data.environment}`
      );
    } catch (error) {
      setHealthMessage(`Connection error: ${error.message}`);
    } finally {
      setHealthLoading(false);
    }
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="container topbar-inner">
          <div>
            <h1>AI Resume Analyzer</h1>
            <p className="subtitle">
              Evidence-Grounded Compatibility Assessment (Decision Support Only)
            </p>
          </div>
          <nav className="nav-links" aria-label="Primary navigation">
            <button
              type="button"
              className={`nav-btn ${activeTab === "individual" ? "active" : ""}`}
              onClick={() => setActiveTab("individual")}
            >
              Individual Analysis
            </button>
            <button
              type="button"
              className={`nav-btn ${activeTab === "bulk" ? "active" : ""}`}
              onClick={() => setActiveTab("bulk")}
            >
              HR Bulk Screening
            </button>
          </nav>
        </div>
      </header>

      <main className="container">
        <section className="card status-card">
          <div className="status-row">
            <div>
              <h2>Backend Connection</h2>
              <p className="muted">{healthMessage}</p>
            </div>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={handleHealthCheck}
              disabled={healthLoading}
            >
              {healthLoading ? "Checking..." : "Check Backend Health"}
            </button>
          </div>
        </section>

        {activeTab === "individual" ? <IndividualPage /> : <BulkPage />}
      </main>
    </div>
  );
}
