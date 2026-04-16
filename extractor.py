from __future__ import annotations

import json
import os
import re
from typing import Any

from playbook import classify_clause, get_playbook_view

try:
    import httpx
except ImportError:  # pragma: no cover
    httpx = None


HF_CHAT_COMPLETIONS_URL = "https://router.huggingface.co/v1/chat/completions"
DEFAULT_HF_MODEL = "Qwen/Qwen2.5-7B-Instruct-1M:cheapest"


def build_extraction_prompt(clause_text: str, clause_type_hint: str) -> str:
    return f"""
You are extracting structured contract clause data.

Return STRICT JSON only.
Do not include markdown.
Do not include explanation.

Schema:
{{
  "clause_type": "liability | indemnity | termination | confidentiality | unknown",
  "parties": {{
    "obligated": ["..."],
    "benefited": ["..."]
  }},
  "obligation": "...",
  "risk_type": "...",
  "attributes": {{
    "mutual": true,
    "one_sided": false,
    "capped": null,
    "cap_scope": "...",
    "carve_outs": [],
    "indemnifies_for": [],
    "defense_control": null,
    "termination_for_convenience": null,
    "termination_for_breach": null,
    "cure_period_days": null,
    "notice_period_days": null,
    "confidentiality_duration": "...",
    "time_limited": null,
    "exceptions_present": null,
    "survives_termination": null,
    "broad_obligation": null
  }}
}}

Clause type hint: {clause_type_hint}
Clause:
{clause_text}
""".strip()


def extract_clause_structure(clause_text: str, clause_id: str) -> dict[str, Any]:
    clause_type = classify_clause(clause_text)
    if os.getenv("USE_LLM_EXTRACTION", "").lower() == "true":
        llm_result = extract_with_llm(clause_text, clause_type)
        if llm_result:
            llm_result["clause_id"] = clause_id
            llm_result["clause_text"] = clause_text
            llm_result["playbook_view"] = get_playbook_view(llm_result.get("clause_type", clause_type))
            return llm_result

    return extract_with_rules(clause_text, clause_id, clause_type)


def extract_with_llm(clause_text: str, clause_type: str) -> dict[str, Any] | None:
    token = os.getenv("HF_TOKEN")
    if not token or httpx is None:
        return None

    payload = {
        "model": os.getenv("HF_MODEL", DEFAULT_HF_MODEL),
        "messages": [
            {
                "role": "system",
                "content": "You extract structured contract clause data as strict JSON.",
            },
            {
                "role": "user",
                "content": build_extraction_prompt(clause_text, clause_type),
            },
        ],
        "temperature": 0.1,
        "max_tokens": 350,
    }

    try:
        response = httpx.post(
            HF_CHAT_COMPLETIONS_URL,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=float(os.getenv("HF_TIMEOUT_SECONDS", "30")),
        )
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        if isinstance(content, list):
            content = "\n".join(item.get("text", "") for item in content if isinstance(item, dict))
        start = content.find("{")
        end = content.rfind("}")
        if start == -1 or end == -1:
            return None
        parsed = json.loads(content[start : end + 1])
        return {
            "clause_type": parsed.get("clause_type", clause_type),
            "parties_involved": parsed.get("parties", {"obligated": [], "benefited": []}),
            "obligation": parsed.get("obligation", ""),
            "risk_type": parsed.get("risk_type", ""),
            "attributes": parsed.get("attributes", {}),
        }
    except Exception:
        return None


def extract_with_rules(clause_text: str, clause_id: str, clause_type: str) -> dict[str, Any]:
    text = clause_text.lower()
    mutual = any(phrase in text for phrase in ["either party", "each party", "both parties", "respective parties"])
    one_sided = any(
        phrase in text
        for phrase in [
            "customer has no comparable",
            "at any time for any or no reason",
            "sole discretion",
            "you will indemnify",
        ]
    ) or (not mutual and any(term in text for term in ["vendor may", "provider may", "company may", "slack may", "stripe may"]))

    attributes: dict[str, Any] = {
        "mutual": mutual,
        "one_sided": one_sided,
        "capped": None,
        "cap_scope": "",
        "carve_outs": extract_list(text, ["fraud", "willful misconduct", "confidentiality", "indemnity", "gross negligence"]),
        "indemnifies_for": extract_list(text, ["third-party claim", "infringement", "breach", "violation"]),
        "defense_control": any(term in text for term in ["control the defense", "assume the defense", "defend"]),
        "termination_for_convenience": "for convenience" in text or "for any or no reason" in text,
        "termination_for_breach": "material breach" in text or "breach" in text,
        "cure_period_days": extract_days(text, ["cure", "uncured"]),
        "notice_period_days": extract_days(text, ["notice"]),
        "confidentiality_duration": extract_duration(text),
        "time_limited": None,
        "exceptions_present": any(term in text for term in ["publicly available", "already known", "independently developed", "lawfully obtained"]),
        "survives_termination": "survive" in text or "survives termination" in text,
        "broad_obligation": any(
            term in text
            for term in [
                "any and all claims",
                "all claims, damages, and liabilities",
                "for any business purpose",
                "all information disclosed",
            ]
        ),
        "return_or_destroy": any(term in text for term in ["return", "destroy", "delete"]),
    }

    if clause_type == "liability":
        attributes["capped"] = any(term in text for term in ["limited to", "not exceed", "cap amount", "aggregate liability"])
        if any(term in text for term in ["disclaims all liability", "no liability whatsoever", "$1.00 usd"]):
            attributes["capped"] = False
        attributes["cap_scope"] = derive_cap_scope(text)
        obligation = "allocates liability and damages exposure"
        risk_type = "uncapped_exposure" if attributes["capped"] is False else "liability_allocation"
    elif clause_type == "indemnity":
        obligation = "indemnifies and defends against specified claims"
        risk_type = "broad_indemnity" if attributes["broad_obligation"] or one_sided else "claim_allocation"
    elif clause_type == "termination":
        obligation = "sets termination rights and exit conditions"
        risk_type = "termination_imbalance" if one_sided else "exit_rights"
    elif clause_type == "confidentiality":
        obligation = "restricts use and disclosure of confidential information"
        attributes["time_limited"] = any(term in text for term in ["years", "months", "30 days", "two years", "three years"])
        if any(term in text for term in ["in perpetuity", "perpetual", "unless and until"]):
            attributes["time_limited"] = False
        risk_type = "confidentiality_overreach" if one_sided or attributes["time_limited"] is False else "information_protection"
    else:
        obligation = "unsupported clause"
        risk_type = "unknown"

    return {
        "clause_id": clause_id,
        "clause_text": clause_text,
        "clause_type": clause_type,
        "parties_involved": derive_parties(text, mutual, one_sided),
        "obligation": obligation,
        "risk_type": risk_type,
        "attributes": attributes,
        "playbook_view": get_playbook_view(clause_type),
    }


def derive_parties(text: str, mutual: bool, one_sided: bool) -> dict[str, list[str]]:
    if mutual:
        return {"obligated": ["Vendor", "Customer"], "benefited": ["Vendor", "Customer"]}
    if "customer" in text and ("vendor" in text or "provider" in text or "company" in text):
        if one_sided and any(term in text for term in ["vendor may", "provider may", "company may", "slack may", "stripe may"]):
            return {"obligated": ["Customer"], "benefited": ["Vendor"]}
        return {"obligated": ["Vendor"], "benefited": ["Customer"]}
    return {"obligated": [], "benefited": []}


def extract_days(text: str, context_terms: list[str]) -> int | None:
    if not any(term in text for term in context_terms):
        return None
    match = re.search(r"(\d+)\s*\(?\d*\)?\s*days", text)
    return int(match.group(1)) if match else None


def extract_duration(text: str) -> str:
    if "in perpetuity" in text or "perpetual" in text:
        return "perpetual"
    match = re.search(r"(\d+)\s*(year|years|month|months)", text)
    if match:
        return f"{match.group(1)} {match.group(2)}"
    return ""


def derive_cap_scope(text: str) -> str:
    if "fees paid" in text:
        return "fees paid"
    if "$1.00" in text or "$1" in text:
        return "nominal monetary cap"
    if "cap amount" in text:
        return "contractual cap amount"
    return ""


def extract_list(text: str, values: list[str]) -> list[str]:
    return [value for value in values if value in text]
