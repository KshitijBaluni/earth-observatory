# In-product AI: design proposal (#21)

Status: **proposal, nothing built.** The owner must make the decisions at the end of this file before any code is written.
System design: [ARCHITECTURE.md](ARCHITECTURE.md). Progress: [STATUS.md](STATUS.md).

## What it is for

Two features. Both help a reviewer read the data faster. Neither decides anything.

1. **Evidence summary per alert.** A short plain-language summary of what the stored records say about one alert:
   the detection, linked evidence, nearby species records and human-activity entries, with what is missing.
2. **Alert triage.** Sorts new live alerts into a review order (look first / later / low value) with a one-line
   reason. A person still sets every status. The model never changes a record.

Out of scope for v1: chat, agents with tools, reading imagery, web search, anything client-side, and any wording
that suggests a legal violation, a confirmed event or certified restoration.

## How it works

```mermaid
flowchart LR
  DB[(SQLite<br/>alert + evidence + context)] --> J[worker job<br/>app/jobs/ai_summaries.py<br/>off by default]
  J -->|stored fields only, as data| C[Claude API<br/>official anthropic SDK<br/>server-side key]
  C -->|JSON, schema-checked| V[validator<br/>cited ids exist,<br/>banned wording]
  V -->|pass| T[(ai_output table)]
  V -. fail .-> L[source_run error, nothing stored]
  T --> API["GET /api/v1/ai/{alert_id}"] --> UI[record panel<br/>labelled AI-generated]
```

- **Where it runs.** A worker job, like the imagery pre-render (`app/jobs/prerender.py`). Off unless the
  Anthropic key is set and a per-run limit is above 0 (names go in `.env.example` when built; no values). The key
  never reaches the browser. A daily cap like `IMAGERY_DAILY_LIMIT` bounds spend.
- **Live data only.** Demo mode shows one fixed, hand-written example labelled "Demo" and makes no API call,
  the same as imagery (no real-looking output next to simulated alerts).
- **Input.** Only fields already stored on the rows: ids, category, type, dates, confidence, area, source, licence,
  evidence method/status/notes, and the ids and species of nearby occurrences. No personal data is stored, so none is
  sent. Free text from sources (evidence notes, GBIF fields) goes in a clearly marked data block and is treated as
  untrusted.
- **Output.** Structured outputs (`output_config.format` with a JSON schema): `summary` (≤ 80 words), `points[]`
  (each with the record ids it rests on), `gaps[]` (what is missing or unverified), and for triage
  `review_order` (`first` / `later` / `low`) plus a `reason`.
- **Checks before storing.** Every cited id must be in the input. The text must not contain wording the UI rules
  ban ("illegal", "violation", "proven", "confirmed deforestation", "certified"). On a failed check, a refusal
  (`stop_reason: "refusal"`) or a truncated reply, nothing is stored and the run records the error (secrets redacted
  with `app.jobs.scheduler.redact`).
- **Storage.** New table `ai_output`: `record_id`, `kind` (summary / triage), `model`, `prompt_version`,
  `input_hash`, `output_json`, `created_at`, token counts. Unique on (`record_id`, `kind`). It is regenerated only
  when `input_hash` changes (new evidence, status change) or `prompt_version` is bumped.
- **UI.** In the record panel, under the record: "AI-generated summary of the stored records. Not verified, not
  evidence." Each point links to the records it cites. The model name and generation date are shown. Triage only
  changes the sort order of the alerts table when the user picks "Suggested review order"; the default order stays
  as today.

## Model, cost, limits

- **Model.** Claude Opus 5.5 (`claude-opus-5-5`, $4 / $20 per million input / output tokens) at `effort: "low"`.
  Claude Haiku 5.5 ($0.10 / $0.50) is much cheaper and probably good enough for short summaries. Which one is
  an owner decision; a small eval (below) should settle it with numbers rather than guesses.
- **Rough cost.** About 2,000 input and 400 output tokens per alert: ≈ $0.016 per summary on Opus 5.5,
  ≈ $0.0004 on Haiku 5.5. 100 new alerts a day ≈ $1.60 or $0.04 a day. Triage runs through the Message Batches
  API (not latency-sensitive), which halves the cost. Prompt caching covers the fixed instructions.
- **Refusals.** Check `stop_reason` before reading output. With Opus 5.5, use the server-side `fallbacks`
  parameter so a declined request is retried on the fallback model; with Haiku 5.5 there is no server-side
  fallback, so the alert is simply skipped and retried on the next run.
- **No tools, no agent loop.** One request per alert. With no tools, a prompt-injection attempt in source text
  can at worst produce a bad summary, which the validator and the "not verified" label contain.

## Testing

- Unit tests mock the Claude API with `httpx.MockTransport`, like the source adapters (the `anthropic` SDK takes
  an `httpx` client). Tests never call the real API: valid reply, refusal, truncated reply, unknown cited id,
  banned wording, unchanged `input_hash` (no new call).
- A small eval set: about 20 hand-written alert bundles (no real people, no personal data) with the properties a
  good summary must have (cites only given ids, mentions the missing field-check, no banned words). Run by hand by
  the owner with a real key before turning the job on, and again when the prompt or model changes.

## Build order (once approved)

1. `ai_output` table + migration, the job behind its flag, prompt v1, validator, mocked tests. No UI.
2. `GET /api/v1/ai/{alert_id}` and the record-panel section with its label; demo example.
3. Triage through the Batches API and the optional "Suggested review order" sort.

## Owner decisions

1. **Go / no-go and budget.** Turn this on at all, and a monthly spend cap (sets the daily limit).
2. **Account and key.** Which Anthropic account pays and holds the server key (related: #11 uses the same
   choice between an API key and a subscription token, but in-product use needs an API key).
3. **Model.** Opus 5.5 at low effort, or Haiku 5.5 for cost. Can be decided after the eval.
4. **Data handling.** Whether sending stored records (CC0 / CC BY / Copernicus / NASA data, no personal data) to
   the Claude API fits the product's terms and privacy notice, and whether a data region is needed.
5. **Who sees it.** Public Connected mode, or only signed-in collaborators once #17 exists.
