from datetime import datetime, timezone

from app import db, llm_client
from app.models import AlertIn, Severity


async def process_alert(alert: AlertIn) -> dict:
    classification = await llm_client.classify_alert(alert.host, alert.message)

    severity_raw = str(classification.get("severity", "info")).lower()
    severity = severity_raw if severity_raw in Severity.__members__ else "info"

    incident = {
        "source": alert.source,
        "host": alert.host,
        "message": alert.message,
        "severity": severity,
        "probable_cause": classification.get("probable_cause", "unknown"),
        "suggested_action": classification.get("suggested_action", "manual investigation required"),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    incident_id = await db.insert_incident(incident)
    incident["id"] = incident_id
    return incident


async def build_runbook(incident_id: int) -> str:
    incident = await db.get_incident(incident_id)
    if incident is None:
        raise ValueError(f"Incident {incident_id} not found")

    incident_text = (
        f"Host: {incident['host']}\n"
        f"Source: {incident['source']}\n"
        f"Severity: {incident['severity']}\n"
        f"Alert message: {incident['message']}\n"
        f"Probable cause: {incident['probable_cause']}\n"
        f"Suggested action: {incident['suggested_action']}"
    )
    return await llm_client.generate_runbook(incident_text)
