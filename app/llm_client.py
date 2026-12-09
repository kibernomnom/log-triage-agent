import asyncio
import json
import logging

import aiohttp

from app.config import settings

log = logging.getLogger(__name__)

TRIAGE_SYSTEM_PROMPT = """You are an incident triage assistant for infrastructure operations.
Given an alert, respond ONLY with valid JSON matching this schema:
{"severity": "critical|high|medium|low|info", "probable_cause": "short string", "suggested_action": "short string"}
No markdown, no explanation, just the JSON object."""

RUNBOOK_SYSTEM_PROMPT = """You are a senior SRE writing a postmortem/runbook draft.
Given incident details, write a concise markdown runbook with sections:
## Summary, ## Impact, ## Probable Cause, ## Remediation Steps, ## Follow-up Actions.
Be factual and terse, do not invent specifics not given."""


class LLMError(RuntimeError):
    pass


async def _chat(messages: list[dict], max_retries: int = 2) -> str:
    timeout = aiohttp.ClientTimeout(total=settings.llm_timeout_seconds)
    payload = {
        "model": settings.llm_model,
        "messages": messages,
        "temperature": 0.2,
    }
    last_exc: Exception | None = None
    async with aiohttp.ClientSession(timeout=timeout) as session:
        for attempt in range(1, max_retries + 1):
            try:
                async with session.post(
                    f"{settings.llm_base_url}/chat/completions", json=payload
                ) as resp:
                    resp.raise_for_status()
                    data = await resp.json()
                    return data["choices"][0]["message"]["content"]
            except (aiohttp.ClientError, asyncio.TimeoutError, KeyError) as exc:
                last_exc = exc
                log.warning("LLM call failed (attempt %s/%s): %s", attempt, max_retries, exc)
                await asyncio.sleep(1.5 * attempt)
    raise LLMError(f"LLM request failed after {max_retries} attempts: {last_exc}")


async def classify_alert(host: str, message: str) -> dict:
    content = await _chat(
        [
            {"role": "system", "content": TRIAGE_SYSTEM_PROMPT},
            {"role": "user", "content": f"Host: {host}\nAlert: {message}"},
        ]
    )
    try:
        return json.loads(content)
    except json.JSONDecodeError as exc:
        raise LLMError(f"Model returned non-JSON output: {content!r}") from exc


async def generate_runbook(incident_text: str) -> str:
    return await _chat(
        [
            {"role": "system", "content": RUNBOOK_SYSTEM_PROMPT},
            {"role": "user", "content": incident_text},
        ]
    )
