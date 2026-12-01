/**
 * Static UI preview fixtures (used only when clicking "Load Sample Preview"
 * so you can inspect the React UI layout before Phases 6-17 backend logic is built).
 */

export const SAMPLE_INDIVIDUAL_REPORT = {
  session_id: "sample-session-001",
  candidate_id: "cand-alice-001",
  filename: "alice_backend_resume.pdf",
  processing_status: "scored",
  ocr_used: false,
  page_count: 2,
  score: {
    is_score_available: true,
    unavailable_reason: null,
    label: "Project-defined compatibility estimate (not a universal ATS score)",
    total_score: 82.5,
    categories: [
      { name: "Skills Match", weight_pct: 40, earned_pct: 34.0 },
      { name: "Experience Match", weight_pct: 25, earned_pct: 21.5 },
      { name: "Keyword & Context Match", weight_pct: 15, earned_pct: 12.0 },
      { name: "Education", weight_pct: 10, earned_pct: 8.0 },
      { name: "Readability & Structure", weight_pct: 10, earned_pct: 7.0 },
    ],
  },
  highlights: {
    skills_summary: "Found: Python, FastAPI, PostgreSQL, REST APIs. Not evidenced: Kubernetes.",
    experience_summary: "3.5 years backend engineering aligned with 3+ years JD requirement.",
    education_summary: "B.Tech in Computer Science matches Bachelor's requirement.",
  },
  assessments: [
    {
      requirement: "3+ years of Python & FastAPI backend development",
      category: "experience",
      priority: "required",
      status: "Found",
      source_page: 1,
      source_section: "Experience",
      evidence_snippet:
        "Built and maintained production REST microservices in Python and FastAPI (Jan 2022 – Present).",
      explanation: "Explicitly confirms >3 years of Python and FastAPI production work.",
    },
    {
      requirement: "PostgreSQL schema design and SQL optimization",
      category: "skill",
      priority: "required",
      status: "Found",
      source_page: 1,
      source_section: "Skills",
      evidence_snippet: "Databases: PostgreSQL, SQLAlchemy, Alembic migrations, indexing.",
      explanation: "Explicitly listed under technical skills and database experience.",
    },
    {
      requirement: "Docker containerization",
      category: "skill",
      priority: "preferred",
      status: "Needs verification",
      source_page: 2,
      source_section: "Projects",
      evidence_snippet: "Packaged local demo environment using container configuration scripts.",
      explanation: "Mentions containers indirectly; confirm production Docker experience.",
    },
    {
      requirement: "Kubernetes orchestration",
      category: "skill",
      priority: "preferred",
      status: "Not evidenced",
      source_page: null,
      source_section: null,
      evidence_snippet: null,
      explanation: "No mention of Kubernetes found in the supplied resume.",
    },
  ],
  improvement_suggestions: [
    "Add explicit details on container tooling (e.g., Dockerfiles or Compose) if you have hands-on experience.",
    "Clarify measurable backend performance outcomes (latency, throughput) under Experience.",
    "If you have Kubernetes exposure, include concrete project context; otherwise leave it off.",
  ],
};

export const SAMPLE_BULK_RESPONSE = {
  session_id: "sample-bulk-session-001",
  job_title: "Python Backend Engineer",
  total_uploaded: 3,
  ranked_candidates: [
    SAMPLE_INDIVIDUAL_REPORT,
    {
      ...SAMPLE_INDIVIDUAL_REPORT,
      candidate_id: "cand-carol-002",
      filename: "carol_fullstack_resume.pdf",
      ocr_used: true,
      page_count: 1,
      score: {
        is_score_available: true,
        unavailable_reason: null,
        label: "Project-defined compatibility estimate (not a universal ATS score)",
        total_score: 68.0,
        categories: [
          { name: "Skills Match", weight_pct: 40, earned_pct: 27.0 },
          { name: "Experience Match", weight_pct: 25, earned_pct: 17.0 },
          { name: "Keyword & Context Match", weight_pct: 15, earned_pct: 10.0 },
          { name: "Education", weight_pct: 10, earned_pct: 8.0 },
          { name: "Readability & Structure", weight_pct: 10, earned_pct: 6.0 },
        ],
      },
      highlights: {
        skills_summary: "Found: Python, SQL. Needs verification: FastAPI. Not evidenced: Kubernetes.",
        experience_summary: "2 years general web development (below 3+ years target).",
        education_summary: "B.Sc. in Information Technology.",
      },
      assessments: [
        {
          requirement: "3+ years of Python & FastAPI backend development",
          category: "experience",
          priority: "required",
          status: "Needs verification",
          source_page: 1,
          source_section: "Experience",
          evidence_snippet: "Developed Flask and Python web endpoints (2023–2025).",
          explanation: "Shows 2 years Python/Flask; FastAPI and 3+ years not explicitly evidenced.",
        },
      ],
      improvement_suggestions: [
        "Highlight any FastAPI or async Python projects if applicable.",
      ],
    },
  ],
  unassessed_candidates: [
    {
      candidate_id: "cand-bob-003",
      filename: "bob_scanned_blurry.pdf",
      processing_status: "insufficient_evidence",
      reason: "Insufficient evidence — score unavailable (only 1 readable section extracted)",
    },
    {
      candidate_id: "cand-bad-004",
      filename: "corrupted_upload.pdf",
      processing_status: "extraction_error",
      reason: "Extraction error: unable to read valid PDF pages.",
    },
  ],
};
