from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from typing import Any

import httpx

from app.schemas.verify import VerifyRequest, VerifyResponse
from app.services.hf_client import DEFAULT_HF_MODEL, HF_CHAT_COMPLETIONS_URL
from app.services.knowledge_service import get_relationship_knowledge
from app.services.playbook_service import detect_clause_type


DAY_PATTERN = re.compile(r"(\d+)\s*\(?\d*\)?\s*days", re.IGNORECASE)

CALIFORNIA_OVERLAY = {
    "UNCAPPED_INDEMNITY_EXPOSURE": [
        {
            "title": "California Civil Code § 2778",
            "source_type": "official_statute",
            "source_url": "https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?lawCode=CIV&sectionNum=2778.",
            "excerpt": "California provides default interpretive rules for indemnity obligations.",
            "jurisdiction": "california",
        },
        {
            "title": "California Civil Code § 1668",
            "source_type": "official_statute",
            "source_url": "https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?lawCode=CIV&sectionNum=1668.",
            "excerpt": "California restricts contractual terms that exempt fraud, willful injury, or legal violations.",
            "jurisdiction": "california",
        },
    ],
    "INDEMNITY_WITHOUT_LIABILITY_LIMIT": [
        {
            "title": "California Civil Code § 2778",
            "source_type": "official_statute",
            "source_url": "https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?lawCode=CIV&sectionNum=2778.",
            "excerpt": "Indemnity obligations should be interpreted carefully because scope and defense duties can expand exposure.",
            "jurisdiction": "california",
        }
    ],
    "CONFIDENTIALITY_OVERREACH": [
        {
            "title": "California Civil Code § 1670.5",
            "source_type": "official_statute",
            "source_url": "https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?lawCode=CIV&sectionNum=1670.5.",
            "excerpt": "California permits courts to refuse enforcement of unconscionable contract clauses.",
            "jurisdiction": "california",
        }
    ],
}


@dataclass
class Citation:
    title: str
    source_type: str
    source_url: str
    excerpt: str = ""
    jurisdiction: str = "general_us"


@dataclass
class ExtractedClause:
    clause_id: str
    clause_text: str
    clause_type: str
    parties_involved: dict[str, list[str]]
    obligation: str
    risk_type: str
    attributes: dict[str, Any] = field(default_factory=dict)
    playbook_view: dict[str, str] = field(default_factory=dict)


@dataclass
class GraphEdge:
    source: str
    target: str
    edge_type: str
    detail: str


@dataclass
class VerificationIssue:
    issue_code: str
    issue: str
    severity: str
    clauses_involved: list[str]
    clause_ids: list[str]
    reason: str
    relationship_type: str
    suggested_fix: str
    confidence: str
    citations: list[Citation] = field(default_factory=list)
    validation_layers: list[str] = field(default_factory=list)


def verify_contract(request: VerifyRequest) -> VerifyResponse:
    clause_texts = split_clauses(request.document_text)
    clauses: list[ExtractedClause] = [
        extract_clause(clause_text, f"clause_{index}", request.use_llm_extraction)
        for index, clause_text in enumerate(clause_texts, start=1)
    ]

    relationship_kb = get_relationship_knowledge([clause.clause_type for clause in clauses])
    graph_nodes, graph_edges, relationship_insights = build_graph(clauses, relationship_kb)

    rule_issues = run_verification_rules(clauses, relationship_kb)
    llm_issues = run_relationship_agent(clauses, graph_edges, relationship_kb) if request.use_llm_extraction else []
    jurisdiction_issues = run_jurisdiction_agent(rule_issues + llm_issues, clauses, request.jurisdiction)

    issues = merge_issues(rule_issues + llm_issues + jurisdiction_issues)
    issues = attach_knowledge_citations(issues, relationship_kb)
    issues = run_critic_agent(issues, clauses, graph_edges, request.jurisdiction)

    return VerifyResponse(
        clauses=[
            {
                "clause_id": clause.clause_id,
                "clause_text": clause.clause_text,
                "clause_type": clause.clause_type,
                "parties_involved": clause.parties_involved,
                "obligation": clause.obligation,
                "risk_type": clause.risk_type,
                "attributes": clause.attributes,
                "playbook_view": clause.playbook_view,
            }
            for clause in clauses
        ],
        graph_nodes=graph_nodes,
        graph_edges=[edge.__dict__ for edge in graph_edges],
        relationship_insights=relationship_insights,
        issues=[
            {
                **issue.__dict__,
                "citations": [citation.__dict__ for citation in issue.citations],
            }
            for issue in issues
        ],
    )


def split_clauses(document_text: str) -> list[str]:
    normalized = document_text.replace("\r\n", "\n").strip()
    if not normalized:
        return []
    return [chunk.strip() for chunk in normalized.split("\n\n") if chunk.strip()]


def extract_clause(clause_text: str, clause_id: str, use_llm_extraction: bool) -> ExtractedClause:
    clause_type = detect_clause_type(clause_text)

    if use_llm_extraction:
        llm_payload = run_extractor_agent(clause_text, clause_type)
        if llm_payload:
            return ExtractedClause(
                clause_id=clause_id,
                clause_text=clause_text,
                clause_type=str(llm_payload.get("clause_type", clause_type)),
                parties_involved=coerce_parties(llm_payload.get("parties_involved")),
                obligation=str(llm_payload.get("obligation", "")),
                risk_type=str(llm_payload.get("risk_type", "")),
                attributes=coerce_dict(llm_payload.get("attributes")),
                playbook_view=get_playbook_view(str(llm_payload.get("clause_type", clause_type))),
            )

    return extract_with_rules(clause_text, clause_id, clause_type)


def run_extractor_agent(clause_text: str, clause_type: str) -> dict[str, Any] | None:
    prompt = f"""
Return strict JSON only.
Schema:
{{
  "clause_type": "liability | indemnity | termination | confidentiality | unknown",
  "parties_involved": {{"obligated": ["..."], "benefited": ["..."]}},
  "obligation": "...",
  "risk_type": "...",
  "attributes": {{
    "mutual": true,
    "one_sided": false,
    "capped": null,
    "cap_scope": "",
    "carve_outs": [],
    "indemnifies_for": [],
    "defense_control": null,
    "termination_for_convenience": null,
    "termination_for_breach": null,
    "cure_period_days": null,
    "notice_period_days": null,
    "confidentiality_duration": "",
    "time_limited": null,
    "exceptions_present": null,
    "survives_termination": null,
    "broad_obligation": null
  }}
}}
Clause type hint: {clause_type}
Clause:
{clause_text}
""".strip()
    return call_hf_json(
        "You are an extraction agent for commercial contracts. Output only strict JSON and normalize the clause facts.",
        prompt,
        max_tokens=420,
    )


def run_relationship_agent(
    clauses: list[ExtractedClause],
    graph_edges: list[GraphEdge],
    relationship_kb: list[dict[str, Any]],
) -> list[VerificationIssue]:
    if not clauses:
        return []

    payload = {
        "clauses": [
            {
                "clause_id": clause.clause_id,
                "clause_type": clause.clause_type,
                "obligation": clause.obligation,
                "risk_type": clause.risk_type,
                "attributes": clause.attributes,
            }
            for clause in clauses
        ],
        "graph_edges": [edge.__dict__ for edge in graph_edges],
        "knowledge": [
            {
                "title": entry["title"],
                "relationship_principles": entry.get("relationship_principles", []),
                "issue_codes": entry.get("issue_codes", []),
                "preferred_position": entry.get("preferred_position", ""),
            }
            for entry in relationship_kb
        ],
    }
    prompt = f"""
Review these clause facts and graph relationships. Return strict JSON only.
Schema:
{{
  "issues": [
    {{
      "issue_code": "...",
      "issue": "...",
      "severity": "HIGH | MEDIUM | LOW",
      "clauses_involved": ["..."],
      "clause_ids": ["..."],
      "reason": "...",
      "relationship_type": "...",
      "suggested_fix": "...",
      "confidence": "high | medium | low"
    }}
  ]
}}
Only return issues that are supported by cross-clause interactions, not single-clause commentary.
Data:
{json.dumps(payload)}
""".strip()
    response = call_hf_json(
        "You are a relationship-verification agent. Find only real cross-clause contract inconsistencies.",
        prompt,
        max_tokens=600,
    )
    if not response:
        return []
    return [normalize_issue(issue, ["llm_relationship_agent"]) for issue in response.get("issues", []) if isinstance(issue, dict)]


def run_jurisdiction_agent(
    issues: list[VerificationIssue],
    clauses: list[ExtractedClause],
    jurisdiction: str,
) -> list[VerificationIssue]:
    if jurisdiction.lower() != "california":
        return []

    overlay_issues: list[VerificationIssue] = []
    by_type = {clause.clause_type: clause for clause in clauses}

    for issue in issues:
        if issue.issue_code == "UNCAPPED_INDEMNITY_EXPOSURE" and "liability" in by_type:
            liability = by_type["liability"]
            carve_outs = [str(item).lower() for item in liability.attributes.get("carve_outs", [])]
            if "fraud" not in carve_outs and "willful misconduct" not in carve_outs:
                overlay_issues.append(
                    VerificationIssue(
                        issue_code="CALIFORNIA_PUBLIC_POLICY_GAP",
                        issue="California public-policy carve-outs are not clearly preserved",
                        severity="MEDIUM",
                        clauses_involved=["liability"],
                        clause_ids=[liability.clause_id],
                        reason="The liability structure does not clearly preserve fraud or willful-misconduct style carve-outs, which is a California review trigger.",
                        relationship_type="jurisdiction_overlay",
                        suggested_fix="Add explicit carve-outs for fraud, willful misconduct, and other non-waivable misconduct categories.",
                        confidence="medium",
                        citations=[Citation(**citation) for citation in CALIFORNIA_OVERLAY["UNCAPPED_INDEMNITY_EXPOSURE"]],
                        validation_layers=["jurisdiction_overlay"],
                    )
                )

        if issue.issue_code == "CONFIDENTIALITY_OVERREACH" and "confidentiality" in by_type:
            confidentiality = by_type["confidentiality"]
            if confidentiality.attributes.get("time_limited") is False:
                overlay_issues.append(
                    VerificationIssue(
                        issue_code="CALIFORNIA_UNCONSCIONABILITY_REVIEW",
                        issue="California unconscionability review recommended",
                        severity="MEDIUM",
                        clauses_involved=["confidentiality"],
                        clause_ids=[confidentiality.clause_id],
                        reason="The confidentiality obligation appears indefinite or overbroad, which should be reviewed for fairness under California contract principles.",
                        relationship_type="jurisdiction_overlay",
                        suggested_fix="Add a defined confidentiality term, standard exceptions, and a narrower use restriction.",
                        confidence="medium",
                        citations=[Citation(**citation) for citation in CALIFORNIA_OVERLAY["CONFIDENTIALITY_OVERREACH"]],
                        validation_layers=["jurisdiction_overlay"],
                    )
                )

    return overlay_issues


def run_critic_agent(
    issues: list[VerificationIssue],
    clauses: list[ExtractedClause],
    graph_edges: list[GraphEdge],
    jurisdiction: str,
) -> list[VerificationIssue]:
    if not issues:
        return issues

    payload = {
        "jurisdiction": jurisdiction,
        "issues": [
            {
                "issue_code": issue.issue_code,
                "severity": issue.severity,
                "reason": issue.reason,
                "clause_ids": issue.clause_ids,
                "validation_layers": issue.validation_layers,
            }
            for issue in issues
        ],
        "clauses": [
            {
                "clause_id": clause.clause_id,
                "clause_type": clause.clause_type,
                "attributes": clause.attributes,
            }
            for clause in clauses
        ],
        "graph_edges": [edge.__dict__ for edge in graph_edges],
    }
    response = call_hf_json(
        "You are a critic agent. Validate whether each proposed issue is actually supported. Return strict JSON only.",
        (
            "Schema:\n"
            '{"reviews":[{"issue_code":"...","supported":true,"confidence":"high | medium | low","note":"..."}]}\n'
            f"Data:\n{json.dumps(payload)}"
        ),
        max_tokens=400,
    )

    if not response:
        for issue in issues:
            issue.validation_layers = dedupe(issue.validation_layers + ["rule_validation"])
        return issues

    review_map = {
        review.get("issue_code"): review
        for review in response.get("reviews", [])
        if isinstance(review, dict) and review.get("issue_code")
    }

    reviewed: list[VerificationIssue] = []
    for issue in issues:
        review = review_map.get(issue.issue_code)
        if review and review.get("supported") is False and issue.confidence == "low":
            continue
        if review and str(review.get("confidence", "")).lower() in {"high", "medium", "low"}:
            issue.confidence = str(review["confidence"]).lower()
        issue.validation_layers = dedupe(issue.validation_layers + ["critic_agent"])
        reviewed.append(issue)
    return reviewed


def call_hf_json(system_prompt: str, user_prompt: str, max_tokens: int = 450) -> dict[str, Any] | None:
    token = os.getenv("HF_TOKEN")
    if not token:
        return None

    payload = {
        "model": os.getenv("HF_MODEL", DEFAULT_HF_MODEL),
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.1,
        "max_tokens": max_tokens,
    }

    try:
        response = httpx.post(
            HF_CHAT_COMPLETIONS_URL,
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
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
        return json.loads(content[start : end + 1])
    except Exception:
        return None


def extract_with_rules(clause_text: str, clause_id: str, clause_type: str) -> ExtractedClause:
    text = clause_text.lower()
    mutual = any(phrase in text for phrase in ["each party", "either party", "both parties"])
    one_sided = any(
        phrase in text
        for phrase in [
            "customer has no comparable",
            "at any time for any or no reason",
            "sole discretion",
            "you will indemnify",
            "vendor may",
            "provider may",
            "stripe may",
            "slack may",
        ]
    ) and not mutual

    attributes = {
        "mutual": mutual,
        "one_sided": one_sided,
        "capped": None,
        "cap_scope": "",
        "carve_outs": extract_hits(text, ["fraud", "willful misconduct", "confidentiality", "indemnity", "gross negligence"]),
        "indemnifies_for": extract_hits(text, ["third-party claim", "infringement", "breach", "violation"]),
        "defense_control": any(term in text for term in ["control of the defense", "control the defense", "assume the defense", "defend"]),
        "termination_for_convenience": "for convenience" in text or "for any or no reason" in text,
        "termination_for_breach": "material breach" in text or "breach remains uncured" in text,
        "cure_period_days": extract_days(text, ["cure", "uncured"]),
        "notice_period_days": extract_days(text, ["notice"]),
        "confidentiality_duration": extract_duration(text),
        "time_limited": None,
        "exceptions_present": any(term in text for term in ["publicly available", "already known", "independently developed", "lawfully obtained"]),
        "survives_termination": "survive" in text or "survives termination" in text,
        "broad_obligation": any(
            term in text for term in ["any and all claims", "all claims, damages, and liabilities", "for any business purpose"]
        ),
    }

    if clause_type == "liability":
        attributes["capped"] = any(term in text for term in ["limited to", "not exceed", "cap amount", "aggregate liability"])
        if any(term in text for term in ["disclaims all liability", "no liability whatsoever", "$1.00"]):
            attributes["capped"] = False
        attributes["cap_scope"] = derive_cap_scope(text)
        obligation = "allocates liability and damages exposure"
        risk_type = "uncapped_exposure" if attributes["capped"] is False else "liability_allocation"
    elif clause_type == "indemnity":
        obligation = "indemnifies and defends against claims"
        risk_type = "broad_indemnity" if attributes["broad_obligation"] or one_sided else "claim_allocation"
    elif clause_type == "termination":
        obligation = "sets termination rights and exit conditions"
        risk_type = "termination_imbalance" if one_sided else "exit_rights"
    elif clause_type == "confidentiality":
        obligation = "restricts use and disclosure of confidential information"
        attributes["time_limited"] = any(term in text for term in ["year", "years", "month", "months", "30 days"])
        if any(term in text for term in ["in perpetuity", "perpetual", "unless and until"]):
            attributes["time_limited"] = False
        risk_type = "confidentiality_overreach" if one_sided or attributes["time_limited"] is False else "information_protection"
    else:
        obligation = "unsupported clause"
        risk_type = "unknown"

    return ExtractedClause(
        clause_id=clause_id,
        clause_text=clause_text,
        clause_type=clause_type,
        parties_involved=derive_parties(text, mutual, one_sided),
        obligation=obligation,
        risk_type=risk_type,
        attributes=attributes,
        playbook_view=get_playbook_view(clause_type),
    )


def build_graph(
    clauses: list[ExtractedClause],
    relationship_kb: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[GraphEdge], list[str]]:
    nodes = [
        {
            "id": clause.clause_id,
            "type": "Clause",
            "clause_type": clause.clause_type,
            "label": f"{clause.clause_id}: {clause.clause_type}",
            "attributes": clause.attributes,
        }
        for clause in clauses
    ]

    edges: list[GraphEdge] = []
    insights: list[str] = []
    by_type = {clause.clause_type: clause for clause in clauses}

    if "indemnity" in by_type and "liability" in by_type:
        edges.append(
            GraphEdge(
                source=by_type["indemnity"].clause_id,
                target=by_type["liability"].clause_id,
                edge_type="depends_on_limit",
                detail="Indemnity exposure should be checked against liability limits.",
            )
        )

    if "confidentiality" in by_type and "liability" in by_type:
        edges.append(
            GraphEdge(
                source=by_type["confidentiality"].clause_id,
                target=by_type["liability"].clause_id,
                edge_type="interacts_with",
                detail="Confidentiality exposure should be checked against liability limits.",
            )
        )

    for entry in relationship_kb:
        for principle in entry.get("relationship_principles", []):
            if principle not in insights:
                insights.append(principle)

    return nodes, edges, insights


def run_verification_rules(
    clauses: list[ExtractedClause],
    relationship_kb: list[dict[str, Any]],
) -> list[VerificationIssue]:
    by_type = {clause.clause_type: clause for clause in clauses}
    kb_issue_codes = {code for entry in relationship_kb for code in entry.get("issue_codes", [])}
    issues: list[VerificationIssue] = []

    indemnity = by_type.get("indemnity")
    liability = by_type.get("liability")
    termination = by_type.get("termination")
    confidentiality = by_type.get("confidentiality")

    if "UNCAPPED_INDEMNITY_EXPOSURE" in kb_issue_codes or "INDEMNITY_WITHOUT_LIABILITY_LIMIT" in kb_issue_codes:
        issue = detect_uncapped_indemnity(indemnity, liability)
        if issue:
            issues.append(issue)

    if "ONE_SIDED_TERMINATION_IMBALANCE" in kb_issue_codes or "TERMINATION_RIGHTS_ASYMMETRY" in kb_issue_codes:
        issue = detect_termination_imbalance(termination)
        if issue:
            issues.append(issue)

    if "CONFIDENTIALITY_OVERREACH" in kb_issue_codes:
        issue = detect_confidentiality_overreach(confidentiality)
        if issue:
            issues.append(issue)

    if "RISK_PROPAGATION_UNCAPPED_OBLIGATION" in kb_issue_codes or "CONFIDENTIALITY_BREACH_EXPOSURE_PROPAGATION" in kb_issue_codes:
        issues.extend(detect_risk_propagation(indemnity, liability, confidentiality))

    return issues


def detect_uncapped_indemnity(indemnity: ExtractedClause | None, liability: ExtractedClause | None) -> VerificationIssue | None:
    if not indemnity:
        return None

    broad = bool(indemnity.attributes.get("broad_obligation") or indemnity.attributes.get("indemnifies_for"))
    if not broad:
        return None

    if not liability:
        return VerificationIssue(
            issue_code="INDEMNITY_WITHOUT_LIABILITY_LIMIT",
            issue="Indemnity appears without a corresponding liability cap",
            severity="HIGH",
            clauses_involved=["indemnity"],
            clause_ids=[indemnity.clause_id],
            reason="The contract includes a broad indemnity obligation but no limitation-of-liability clause was detected to constrain exposure.",
            relationship_type="indemnity_not_limited_by_liability",
            suggested_fix="Add a liability cap or state explicitly how indemnity exposure is limited.",
            confidence="medium",
            validation_layers=["rule_validation"],
        )

    capped = liability.attributes.get("capped")
    carve_outs = [item.lower() for item in liability.attributes.get("carve_outs", [])]
    if capped is False or "indemnity" in carve_outs:
        return VerificationIssue(
            issue_code="UNCAPPED_INDEMNITY_EXPOSURE",
            issue="Uncapped indemnity exposure",
            severity="HIGH",
            clauses_involved=["indemnity", "liability"],
            clause_ids=[indemnity.clause_id, liability.clause_id],
            reason="The indemnity clause is broad, but the liability clause does not clearly cap indemnity exposure.",
            relationship_type="indemnity_not_limited_by_liability",
            suggested_fix="State explicitly that indemnity is subject to the liability cap or define a separate negotiated cap.",
            confidence="high",
            validation_layers=["rule_validation"],
        )
    return None


def detect_termination_imbalance(termination: ExtractedClause | None) -> VerificationIssue | None:
    if not termination:
        return None
    one_sided = bool(termination.attributes.get("one_sided"))
    convenience = bool(termination.attributes.get("termination_for_convenience"))
    if one_sided and convenience:
        return VerificationIssue(
            issue_code="ONE_SIDED_TERMINATION_IMBALANCE",
            issue="One-sided termination imbalance",
            severity="HIGH",
            clauses_involved=["termination"],
            clause_ids=[termination.clause_id],
            reason="The termination clause grants unilateral convenience rights without comparable protection for the other party.",
            relationship_type="favors_one_party",
            suggested_fix="Make convenience termination mutual or narrow it to justified triggers with notice.",
            confidence="high",
            validation_layers=["rule_validation"],
        )
    if one_sided:
        return VerificationIssue(
            issue_code="TERMINATION_RIGHTS_ASYMMETRY",
            issue="Termination rights are asymmetric",
            severity="MEDIUM",
            clauses_involved=["termination"],
            clause_ids=[termination.clause_id],
            reason="Termination rights appear to favor one party even if convenience language is not explicit.",
            relationship_type="favors_one_party",
            suggested_fix="Balance termination rights and add objective triggers, notice, and cure where possible.",
            confidence="medium",
            validation_layers=["rule_validation"],
        )
    return None


def detect_confidentiality_overreach(confidentiality: ExtractedClause | None) -> VerificationIssue | None:
    if not confidentiality:
        return None

    one_sided = bool(confidentiality.attributes.get("one_sided"))
    time_limited = confidentiality.attributes.get("time_limited")
    exceptions_present = confidentiality.attributes.get("exceptions_present")

    if one_sided and exceptions_present is False:
        severity = "HIGH"
        reason = "The confidentiality clause appears one-sided and omits standard exceptions."
    elif time_limited is False:
        severity = "MEDIUM"
        reason = "The confidentiality clause appears perpetual or indefinite without a clear time limit."
    elif exceptions_present is False:
        severity = "MEDIUM"
        reason = "The confidentiality clause does not appear to include standard carve-outs."
    else:
        return None

    return VerificationIssue(
        issue_code="CONFIDENTIALITY_OVERREACH",
        issue="Confidentiality overreach",
        severity=severity,
        clauses_involved=["confidentiality"],
        clause_ids=[confidentiality.clause_id],
        reason=reason,
        relationship_type="overbroad_confidentiality_obligation",
        suggested_fix="Add standard exceptions, define a reasonable duration, and ensure the obligation is appropriately mutual.",
        confidence="medium",
        validation_layers=["rule_validation"],
    )


def detect_risk_propagation(
    indemnity: ExtractedClause | None,
    liability: ExtractedClause | None,
    confidentiality: ExtractedClause | None,
) -> list[VerificationIssue]:
    issues: list[VerificationIssue] = []

    if indemnity and liability and indemnity.attributes.get("broad_obligation") and liability.attributes.get("capped") is False:
        issues.append(
            VerificationIssue(
                issue_code="RISK_PROPAGATION_UNCAPPED_OBLIGATION",
                issue="Risk propagation from broad obligation plus weak limitation",
                severity="HIGH",
                clauses_involved=["indemnity", "liability"],
                clause_ids=[indemnity.clause_id, liability.clause_id],
                reason="A broad indemnity obligation combined with a weak liability limitation can magnify downstream exposure.",
                relationship_type="broad_obligation_plus_no_limitation",
                suggested_fix="Narrow the indemnity and ensure it is constrained by a meaningful liability cap.",
                confidence="medium",
                validation_layers=["rule_validation"],
            )
        )

    if confidentiality and liability and confidentiality.attributes.get("time_limited") is False and liability.attributes.get("capped") is False:
        issues.append(
            VerificationIssue(
                issue_code="CONFIDENTIALITY_BREACH_EXPOSURE_PROPAGATION",
                issue="Confidentiality breach exposure may propagate without limitation",
                severity="MEDIUM",
                clauses_involved=["confidentiality", "liability"],
                clause_ids=[confidentiality.clause_id, liability.clause_id],
                reason="An overbroad confidentiality obligation may create long-tail exposure when the liability structure is also weak.",
                relationship_type="increases_risk",
                suggested_fix="Add a defined confidentiality duration and align breach exposure with the liability framework.",
                confidence="low",
                validation_layers=["rule_validation"],
            )
        )

    return issues


def attach_knowledge_citations(
    issues: list[VerificationIssue],
    relationship_kb: list[dict[str, Any]],
) -> list[VerificationIssue]:
    citations_by_issue: dict[str, list[Citation]] = {}

    for entry in relationship_kb:
        citation = Citation(
            title=entry.get("title", "Knowledge base guidance"),
            source_type=entry.get("source_type", "playbook_guidance"),
            source_url=entry.get("source_url", ""),
            excerpt=entry.get("rule_summary", ""),
            jurisdiction=entry.get("jurisdiction", "general_us"),
        )
        for issue_code in entry.get("issue_codes", []):
            citations_by_issue.setdefault(issue_code, []).append(citation)

    for issue in issues:
        issue.citations = dedupe_citations(issue.citations + citations_by_issue.get(issue.issue_code, []))
        if issue.issue_code in CALIFORNIA_OVERLAY:
            issue.citations = dedupe_citations(issue.citations + [Citation(**item) for item in CALIFORNIA_OVERLAY[issue.issue_code]])
        issue.validation_layers = dedupe(issue.validation_layers + ["knowledge_layer"])
    return issues


def merge_issues(issues: list[VerificationIssue]) -> list[VerificationIssue]:
    merged: dict[tuple[str, tuple[str, ...]], VerificationIssue] = {}

    for issue in issues:
        key = (issue.issue_code, tuple(issue.clause_ids))
        if key not in merged:
            merged[key] = issue
            continue

        current = merged[key]
        current.validation_layers = dedupe(current.validation_layers + issue.validation_layers)
        current.citations = dedupe_citations(current.citations + issue.citations)
        current.confidence = max_confidence(current.confidence, issue.confidence)
        if len(issue.reason) > len(current.reason):
            current.reason = issue.reason
        if severity_rank(issue.severity) > severity_rank(current.severity):
            current.severity = issue.severity

    return list(merged.values())


def normalize_issue(raw_issue: dict[str, Any], layers: list[str]) -> VerificationIssue:
    return VerificationIssue(
        issue_code=str(raw_issue.get("issue_code", "LLM_RELATIONSHIP_ISSUE")),
        issue=str(raw_issue.get("issue", "Relationship issue")),
        severity=str(raw_issue.get("severity", "MEDIUM")).upper(),
        clauses_involved=[str(item) for item in raw_issue.get("clauses_involved", [])],
        clause_ids=[str(item) for item in raw_issue.get("clause_ids", [])],
        reason=str(raw_issue.get("reason", "The agent detected a cross-clause inconsistency.")),
        relationship_type=str(raw_issue.get("relationship_type", "llm_relationship_check")),
        suggested_fix=str(raw_issue.get("suggested_fix", "Review and align the related clauses.")),
        confidence=str(raw_issue.get("confidence", "medium")).lower(),
        validation_layers=layers[:],
    )


def get_playbook_view(clause_type: str) -> dict[str, str]:
    kb_entries = get_relationship_knowledge([clause_type])
    if not kb_entries:
        return {
            "baseline": "Unsupported clause type.",
            "preferred_position": "Route for manual review.",
            "key_risks": "coverage gap",
        }
    first = kb_entries[0]
    return {
        "baseline": first.get("rule_summary", ""),
        "preferred_position": first.get("preferred_position", ""),
        "key_risks": ", ".join(first.get("red_flags", [])),
    }


def derive_parties(text: str, mutual: bool, one_sided: bool) -> dict[str, list[str]]:
    if mutual:
        return {"obligated": ["Vendor", "Customer"], "benefited": ["Vendor", "Customer"]}
    if one_sided and any(term in text for term in ["vendor", "provider", "company", "slack", "stripe"]):
        return {"obligated": ["Customer"], "benefited": ["Vendor"]}
    if "customer" in text:
        return {"obligated": ["Vendor"], "benefited": ["Customer"]}
    return {"obligated": [], "benefited": []}


def coerce_parties(value: Any) -> dict[str, list[str]]:
    if not isinstance(value, dict):
        return {"obligated": [], "benefited": []}
    obligated = value.get("obligated", [])
    benefited = value.get("benefited", [])
    return {
        "obligated": [str(item) for item in obligated] if isinstance(obligated, list) else [],
        "benefited": [str(item) for item in benefited] if isinstance(benefited, list) else [],
    }


def coerce_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def extract_hits(text: str, values: list[str]) -> list[str]:
    return [value for value in values if value in text]


def extract_days(text: str, context_terms: list[str]) -> int | None:
    if not any(term in text for term in context_terms):
        return None
    match = DAY_PATTERN.search(text)
    return int(match.group(1)) if match else None


def extract_duration(text: str) -> str:
    if "in perpetuity" in text or "perpetual" in text:
        return "perpetual"
    match = re.search(r"(\d+)\s*(year|years|month|months)", text)
    if match:
        return f"{match.group(1)} {match.group(2)}"
    return ""


def derive_cap_scope(text: str) -> str:
    if "fees paid" in text or "amounts paid" in text:
        return "fees_paid"
    if "aggregate liability" in text:
        return "aggregate"
    if "disclaims all liability" in text or "no liability whatsoever" in text:
        return "disclaimer"
    return ""


def dedupe(items: list[str]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for item in items:
        if item and item not in seen:
            seen.add(item)
            ordered.append(item)
    return ordered


def dedupe_citations(citations: list[Citation]) -> list[Citation]:
    seen: set[tuple[str, str]] = set()
    ordered: list[Citation] = []
    for citation in citations:
        key = (citation.title, citation.source_url)
        if key not in seen:
            seen.add(key)
            ordered.append(citation)
    return ordered


def severity_rank(value: str) -> int:
    return {"LOW": 1, "MEDIUM": 2, "HIGH": 3}.get(value.upper(), 0)


def max_confidence(left: str, right: str) -> str:
    rank = {"low": 1, "medium": 2, "high": 3}
    return left if rank.get(left, 0) >= rank.get(right, 0) else right
