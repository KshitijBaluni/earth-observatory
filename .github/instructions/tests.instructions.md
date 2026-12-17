---
applyTo: "backend/tests/**"
---

# Test rules

- Never call a real source API from a test. Mock the HTTP layer with `httpx.MockTransport`
  — follow the existing pattern in `test_firms.py` / `test_gbif.py` rather than inventing a
  new mocking approach.
- No personal data in fixtures: no real emails, phone numbers, or observer names, even as
  "realistic-looking" placeholders copied from a provider's sample response.
- No real API keys or tokens in fixtures or test config — use obvious placeholders.
- Run the full backend check before considering a change done:
  `cd backend && uv run pytest && uv run ruff check . && uv run ruff format --check .`
- If you added or changed a source adapter, test the licence/attribution fields it writes and
  that `enabled()` is false without its key — not just the happy-path row count. Adapters
  don't write `source_run`; the scheduler does, and `test_worker.py` covers that.
