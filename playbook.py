from __future__ import annotations


CLAUSE_TYPES = {
    "liability": ["liability", "damages", "limit", "limitation", "cap", "disclaim"],
    "indemnity": ["indemnify", "indemnification", "hold harmless", "defend", "third-party claim"],
    "termination": ["terminate", "termination", "breach", "cure period", "for convenience"],
    "confidentiality": ["confidential", "confidentiality", "non-disclosure", "proprietary information"],
}


PLAYBOOK_GUIDANCE = {
    "liability": {
        "baseline": "Liability should be capped to a meaningful commercial amount with clear carve-outs.",
        "preferred_position": "Cap liability and define carve-outs for confidentiality breaches, fraud, and willful misconduct.",
        "key_risks": [
            "full liability disclaimer",
            "nominal liability cap",
            "unclear carve-outs",
        ],
    },
    "indemnity": {
        "baseline": "Indemnity should be tied to defined third-party claims with defense and settlement mechanics.",
        "preferred_position": "Narrow indemnity scope and clarify defense control, notice, and settlement consent.",
        "key_risks": [
            "broad any-and-all claims language",
            "one-way indemnity",
            "uncapped indemnity exposure",
        ],
    },
    "termination": {
        "baseline": "Termination should be mutual or clearly justified, with notice and cure periods where appropriate.",
        "preferred_position": "Use objective breach triggers, notice periods, cure periods, and balanced convenience rights.",
        "key_risks": [
            "one-sided convenience termination",
            "immediate termination without cure",
            "accelerated payments on termination",
        ],
    },
    "confidentiality": {
        "baseline": "Confidentiality should include scope limits, exceptions, cleanup mechanics, and a reasonable duration.",
        "preferred_position": "Limit use to the contract purpose, include exceptions, and define survival or time limits.",
        "key_risks": [
            "no exceptions",
            "perpetual obligations",
            "one-sided confidentiality",
        ],
    },
}


def classify_clause(clause_text: str) -> str:
    text = clause_text.lower()
    best_match = "unknown"
    best_score = 0

    for clause_type, keywords in CLAUSE_TYPES.items():
        score = sum(1 for keyword in keywords if keyword in text)
        if score > best_score:
            best_match = clause_type
            best_score = score

    return best_match if best_score > 0 else "unknown"


def get_playbook_view(clause_type: str) -> dict[str, str]:
    guidance = PLAYBOOK_GUIDANCE.get(clause_type)
    if not guidance:
        return {
            "baseline": "Unsupported clause type.",
            "preferred_position": "Route for manual review.",
            "key_risks": "coverage gap",
        }

    return {
        "baseline": guidance["baseline"],
        "preferred_position": guidance["preferred_position"],
        "key_risks": ", ".join(guidance["key_risks"]),
    }
