from __future__ import annotations

import json
import os
from typing import Any

import httpx


HF_CHAT_COMPLETIONS_URL = "https://router.huggingface.co/v1/chat/completions"
DEFAULT_HF_MODEL = "Qwen/Qwen2.5-7B-Instruct-1M:cheapest"


def get_model_assessment(
    clause_text: str,
    clause_type: str,
    playbook_decision: str,
    playbook_risk_level: str,
) -> dict[str, Any]:
    token = os.getenv("HF_TOKEN")
    if not token:
        return fallback_assessment(clause_text, clause_type, playbook_decision, playbook_risk_level)

    payload = {
        "model": os.getenv("HF_MODEL", DEFAULT_HF_MODEL),
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are a contract review assistant. Analyze one contract clause. "
                    "Return JSON only with keys: model_score, confidence_band, "
                    "decision_adjustment, rationale_summary, concerns. "
                    "model_score must be a float between 0 and 1 where higher means the "
                    "playbook outcome appears well-supported. "
                    "If the playbook suggests approve/low-risk, a high score means the clause looks commercially reasonable. "
                    "If the playbook suggests needs_review or redline, a high score means the escalation looks justified. "
                    "concerns must be an array of short strings."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Clause type hint: {clause_type}\n"
                    f"Playbook decision: {playbook_decision}\n"
                    f"Playbook risk level: {playbook_risk_level}\n"
                    "Review this clause and assess whether the clause likely supports the playbook outcome.\n"
                    f"Clause:\n{clause_text}"
                ),
            },
        ],
        "temperature": 0.2,
        "max_tokens": 220,
    }

    timeout_seconds = float(os.getenv("HF_TIMEOUT_SECONDS", "30"))

    try:
        response = httpx.post(
            HF_CHAT_COMPLETIONS_URL,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=timeout_seconds,
        )
        response.raise_for_status()
        content = extract_message_content(response.json())
        parsed = parse_model_json(content)
        return normalize_assessment(parsed, clause_text, clause_type, playbook_decision, playbook_risk_level)
    except Exception:
        return fallback_assessment(clause_text, clause_type, playbook_decision, playbook_risk_level)


def extract_message_content(response_payload: dict[str, Any]) -> str:
    message = response_payload["choices"][0]["message"]["content"]
    if isinstance(message, str):
        return message

    if isinstance(message, list):
        text_parts: list[str] = []
        for item in message:
            if isinstance(item, dict) and item.get("type") == "text":
                text_parts.append(str(item.get("text", "")))
        return "\n".join(text_parts)

    return str(message)


def parse_model_json(content: str) -> dict[str, Any]:
    content = content.strip()

    if content.startswith("```"):
        content = content.strip("`")
        if "\n" in content:
            content = content.split("\n", 1)[1]
        if content.endswith("```"):
            content = content[:-3].strip()

    start = content.find("{")
    end = content.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("Model response did not contain JSON.")

    return json.loads(content[start : end + 1])


def normalize_assessment(
    raw: dict[str, Any],
    clause_text: str,
    clause_type: str,
    playbook_decision: str,
    playbook_risk_level: str,
) -> dict[str, Any]:
    concerns = raw.get("concerns", [])
    if not isinstance(concerns, list):
        concerns = [str(concerns)]

    score = raw.get("model_score", 0.0)
    try:
        numeric_score = float(score)
    except (TypeError, ValueError):
        numeric_score = fallback_assessment(
            clause_text,
            clause_type,
            playbook_decision,
            playbook_risk_level,
        )["model_score"]

    numeric_score = max(0.0, min(1.0, numeric_score))
    confidence_band = str(raw.get("confidence_band", "")).lower()
    if confidence_band not in {"low", "medium", "high"}:
        confidence_band = "high" if numeric_score >= 0.8 else "medium" if numeric_score >= 0.6 else "low"

    return {
        "model_score": numeric_score,
        "confidence_band": confidence_band,
        "decision_adjustment": str(raw.get("decision_adjustment", "hold")),
        "rationale_summary": str(raw.get("rationale_summary", "Model cross-check completed.")),
        "concerns": [str(item) for item in concerns],
    }


def fallback_assessment(
    clause_text: str,
    clause_type: str,
    playbook_decision: str,
    playbook_risk_level: str,
) -> dict[str, Any]:
    text = clause_text.lower()

    if clause_type == "unknown":
        score = 0.45
        summary = "Model fallback sees an unsupported clause type and keeps the result review-only."
        concerns = ["Unsupported clause type"]
    elif playbook_decision == "approve" and playbook_risk_level == "low":
        if "thirty (30) days" in text or "30 days" in text or "undisputed invoice" in text:
            score = 0.9
            summary = "Model fallback agrees the clause looks commercially standard and supports approval."
        else:
            score = 0.82
            summary = "Model fallback generally agrees the clause supports a lower-risk outcome."
        concerns = []
    elif "disclaims all liability" in text:
        score = 0.92
        summary = "Model fallback agrees the playbook escalation is justified because the disclaimer is unusually broad."
        concerns = ["Broad liability disclaimer"]
    elif "for convenience" in text and "no comparable termination right" in text:
        score = 0.9
        summary = "Model fallback agrees the playbook escalation is justified because the termination right is one-sided."
        concerns = ["One-sided termination for convenience"]
    elif "promptly" in text or "commercial norms" in text or "things do not work out" in text:
        score = 0.55
        summary = "Model fallback sees ambiguity and agrees the clause should not be auto-approved."
        concerns = ["Vague drafting"]
    else:
        score = 0.76
        summary = "Model fallback generally supports the current playbook outcome."
        concerns = []

    confidence_band = "high" if score >= 0.8 else "medium" if score >= 0.6 else "low"
    return {
        "model_score": score,
        "confidence_band": confidence_band,
        "decision_adjustment": "hold",
        "rationale_summary": summary,
        "concerns": concerns,
    }
