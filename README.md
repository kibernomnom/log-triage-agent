# Log Triage Agent

An async FastAPI service that automates the first stage of incident response:
it ingests infrastructure alerts, classifies severity and probable cause with
a local LLM, stores the incident, and generates a draft runbook on demand —
without sending any data to a third-party API.

## Why this exists

On-call engineers spend a lot of time on repetitive triage: reading an alert,
guessing severity, writing the first lines of a postmortem. This service
automates that first pass so a human only has to review and act, not start
from a blank page. It's designed to sit behind a webhook from any monitoring
system (Zabbix, Prometheus Alertmanager, syslog forwarder, etc.) and to run
entirely on local infrastructure — the LLM runs on-prem via llama.cpp, so no
alert data ever leaves the network.

## Architecture

Monitoring system (Zabbix / Prometheus / syslog)
        |
        v POST /webhook/alert
+-------------------+ +----------------------+
| FastAPI service |------->| Local LLM |
| (this project) | HTTP | (llama.cpp, OpenAI- |
| |<------- compatible API) |
| SQLite storage | +----------------------+
+-------------------+
        |
        v GET /incidents/{id}/runbook
   Generated markdown runbook


- **FastAPI** — async HTTP API, three endpoints: ingest alert, list incidents,
  generate runbook.
- **aiohttp** — async client to the LLM with timeout + retry handling.
- **aiosqlite** — lightweight persistence, no external DB dependency.
- **llama.cpp (`llama-server`)** — runs any GGUF model locally with an
  OpenAI-compatible `/v1/chat/completions` endpoint; swap models without
  touching application code.

## API

| Method | Path                          | Description                         |
|--------|-------------------------------|--------------------------------------|
| POST   | `/webhook/alert`               | Ingest an alert, returns classified incident |
| GET    | `/incidents`                   | List recent incidents                |
| GET    | `/incidents/{id}/runbook`      | Generate a markdown runbook draft    |
| GET    | `/health`                      | Health check                         |

### Example

```bash
curl -X POST http://localhost:8000/webhook/alert \
  -H "Content-Type: application/json" \
  -d '{"source":"zabbix","host":"srv1","message":"disk usage 95%"}'
```

Response:
```json
{
  "id": 1,
  "source": "zabbix",
  "host": "srv1",
  "message": "disk usage 95%",
  "severity": "high",
  "probable_cause": "large file upload",
  "suggested_action": "expand disk or delete unnecessary files",
  "created_at": "2026-12-09T00:35:25Z"
}
```

## Running locally

Requires a running `llama-server` instance (any OpenAI-compatible endpoint works):

```bash
llama-server -m <model>.gguf --host 0.0.0.0 --port 8080 -t <threads>
```

Then:

```bash
docker compose up --build
```

The service listens on `:8000`. Configure the LLM endpoint via env vars in
`docker-compose.yml` (`TRIAGE_LLM_BASE_URL`, `TRIAGE_LLM_MODEL`,
`TRIAGE_LLM_TIMEOUT_SECONDS`).

## Tech stack

Python 3.12, FastAPI, aiohttp, aiosqlite, Docker, llama.cpp (Qwen2.5-7B-Instruct).
