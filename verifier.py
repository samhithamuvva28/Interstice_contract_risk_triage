from __future__ import annotations

from models import ContractIssue, ExtractedClause


def run_verification_rules(clauses: list[ExtractedClause]) -> list[ContractIssue]:
    by_type = {clause.clause_type: clause for clause in clauses}
    issues: list[ContractIssue] = []

    indemnity = by_type.get("indemnity")
    liability = by_type.get("liability")
    termination = by_type.get("termination")
    confidentiality = by_type.get("confidentiality")

    issue = detect_uncapped_indemnity(indemnity, liability)
    if issue:
        issues.append(issue)

    issue = detect_termination_imbalance(termination)
    if issue:
        issues.append(issue)

    issue = detect_confidentiality_overreach(confidentiality)
    if issue:
        issues.append(issue)

    issues.extend(detect_risk_propagation(indemnity, liability, confidentiality))
    return issues


def detect_uncapped_indemnity(
    indemnity: ExtractedClause | None,
    liability: ExtractedClause | None,
) -> ContractIssue | None:
    if not indemnity:
        return None

    broad = bool(indemnity.attributes.get("broad_obligation") or indemnity.attributes.get("indemnifies_for"))
    if not broad:
        return None

    if not liability:
        return ContractIssue(
            issue_code="INDEMNITY_WITHOUT_LIABILITY_LIMIT",
            issue="Indemnity appears without a corresponding liability cap",
            severity="HIGH",
            clauses_involved=["indemnity"],
            clause_ids=[indemnity.clause_id],
            reason="The contract includes a broad indemnity obligation but no limitation-of-liability clause was detected to constrain exposure.",
            relationship_type="indemnity_not_limited_by_liability",
            suggested_fix="Add a liability cap or state explicitly how indemnity exposure is limited.",
            confidence="medium",
        )

    capped = liability.attributes.get("capped")
    carve_outs = [item.lower() for item in liability.attributes.get("carve_outs", [])]
    if capped is False or "indemnity" in carve_outs:
        return ContractIssue(
            issue_code="UNCAPPED_INDEMNITY_EXPOSURE",
            issue="Uncapped indemnity exposure",
            severity="HIGH",
            clauses_involved=["indemnity", "liability"],
            clause_ids=[indemnity.clause_id, liability.clause_id],
            reason="The indemnity obligation appears broad, but the liability clause does not clearly cap indemnity exposure.",
            relationship_type="indemnity_not_limited_by_liability",
            suggested_fix="State that indemnity is subject to the liability cap or define a separate negotiated cap.",
            confidence="high",
        )
    return None


def detect_termination_imbalance(termination: ExtractedClause | None) -> ContractIssue | None:
    if not termination:
        return None

    one_sided = bool(termination.attributes.get("one_sided"))
    convenience = bool(termination.attributes.get("termination_for_convenience"))
    if one_sided and convenience:
        return ContractIssue(
            issue_code="ONE_SIDED_TERMINATION_IMBALANCE",
            issue="One-sided termination imbalance",
            severity="HIGH",
            clauses_involved=["termination"],
            clause_ids=[termination.clause_id],
            reason="The termination clause appears to grant unilateral convenience rights without comparable protection for the other party.",
            relationship_type="favors_one_party",
            suggested_fix="Make convenience termination mutual or narrow it to specific justified triggers with notice.",
            confidence="high",
        )
    if one_sided:
        return ContractIssue(
            issue_code="TERMINATION_RIGHTS_ASYMMETRY",
            issue="Termination rights are asymmetric",
            severity="MEDIUM",
            clauses_involved=["termination"],
            clause_ids=[termination.clause_id],
            reason="Termination rights appear to favor one party, even if convenience language is not fully explicit.",
            relationship_type="favors_one_party",
            suggested_fix="Balance termination rights and add objective triggers, notice, and cure where possible.",
            confidence="medium",
        )
    return None


def detect_confidentiality_overreach(confidentiality: ExtractedClause | None) -> ContractIssue | None:
    if not confidentiality:
        return None

    one_sided = bool(confidentiality.attributes.get("one_sided"))
    time_limited = confidentiality.attributes.get("time_limited")
    exceptions_present = confidentiality.attributes.get("exceptions_present")

    if one_sided and exceptions_present is False:
        severity = "HIGH"
        reason = "The confidentiality clause appears one-sided and omits standard exceptions, creating overbroad restrictions."
    elif time_limited is False:
        severity = "MEDIUM"
        reason = "The confidentiality clause appears to impose perpetual or indefinite obligations without a clear time limit."
    elif exceptions_present is False:
        severity = "MEDIUM"
        reason = "The confidentiality clause does not appear to include standard carve-outs like public information or independent development."
    else:
        return None

    return ContractIssue(
        issue_code="CONFIDENTIALITY_OVERREACH",
        issue="Confidentiality overreach",
        severity=severity,
        clauses_involved=["confidentiality"],
        clause_ids=[confidentiality.clause_id],
        reason=reason,
        relationship_type="overbroad_confidentiality_obligation",
        suggested_fix="Add standard exceptions, define a reasonable duration, and ensure the confidentiality obligation is appropriately mutual.",
        confidence="medium",
    )


def detect_risk_propagation(
    indemnity: ExtractedClause | None,
    liability: ExtractedClause | None,
    confidentiality: ExtractedClause | None,
) -> list[ContractIssue]:
    issues: list[ContractIssue] = []

    if indemnity and liability:
        if indemnity.attributes.get("broad_obligation") and liability.attributes.get("capped") is False:
            issues.append(
                ContractIssue(
                    issue_code="RISK_PROPAGATION_UNCAPPED_OBLIGATION",
                    issue="Risk propagation from broad obligation plus weak limitation",
                    severity="HIGH",
                    clauses_involved=["indemnity", "liability"],
                    clause_ids=[indemnity.clause_id, liability.clause_id],
                    reason="A broad indemnity obligation combined with a weak or absent liability limitation can magnify downstream exposure.",
                    relationship_type="broad_obligation_plus_no_limitation",
                    suggested_fix="Narrow the indemnity and ensure it is constrained by a meaningful liability cap.",
                    confidence="medium",
                )
            )

    if confidentiality and liability:
        if confidentiality.attributes.get("time_limited") is False and liability and liability.attributes.get("capped") is False:
            issues.append(
                ContractIssue(
                    issue_code="CONFIDENTIALITY_BREACH_EXPOSURE_PROPAGATION",
                    issue="Confidentiality breach exposure may propagate without limitation",
                    severity="MEDIUM",
                    clauses_involved=["confidentiality", "liability"],
                    clause_ids=[confidentiality.clause_id, liability.clause_id],
                    reason="An overbroad confidentiality obligation may create long-tail exposure when the liability structure is also weak.",
                    relationship_type="increases_risk",
                    suggested_fix="Add a defined confidentiality duration and align breach exposure with the liability framework.",
                    confidence="low",
                )
            )

    return issues
