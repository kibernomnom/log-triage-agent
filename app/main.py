import logging

from fastapi import FastAPI, HTTPException

from app import db
from app.llm_client import LLMError
from app.models import AlertIn, Incident, RunbookDraft
from app.triage import build_runbook, process_alert

logging.basicConfig(level=logging.INFO)

app = FastAPI(title="Log Triage Agent")


@app.on_event("startup")
async def on_startup() -> None:
    await db.init_db()


@app.post("/webhook/alert", response_model=Incident, status_code=201)
async def receive_alert(alert: AlertIn) -> Incident:
    try:
        incident = await process_alert(alert)
    except LLMError as exc:
        raise HTTPException(status_code=502, detail=f"LLM classification failed: {exc}") from exc
    return Incident(**incident)


@app.get("/incidents", response_model=list[Incident])
async def get_incidents(limit: int = 50) -> list[Incident]:
    rows = await db.list_incidents(limit)
    return [Incident(**r) for r in rows]


@app.get("/incidents/{incident_id}/runbook", response_model=RunbookDraft)
async def get_runbook(incident_id: int) -> RunbookDraft:
    try:
        markdown = await build_runbook(incident_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except LLMError as exc:
        raise HTTPException(status_code=502, detail=f"LLM runbook generation failed: {exc}") from exc
    return RunbookDraft(incident_id=incident_id, markdown=markdown)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}
