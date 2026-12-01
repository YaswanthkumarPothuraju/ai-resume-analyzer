"""Security and file-validation helpers (implemented in Phases 8 and 18).

Planned responsibilities:
- Validate uploaded PDF magic bytes (%PDF-) and file-size limits.
- Sanitize filenames and prevent path traversal on temporary disk storage.
- Handle user-supplied BYOK API keys temporarily in memory without logging or DB storage.
"""
