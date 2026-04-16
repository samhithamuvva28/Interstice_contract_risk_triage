PLAYBOOK_CATALOG = {
    "payment": {
        "display_name": "Payment",
        "description": "Evaluates invoice timing, dispute mechanics, late payment remedies, and service suspension leverage.",
        "classification_keywords": ["payment", "invoice", "fees", "pay", "billing", "late fee", "suspend services"],
        "fields_to_extract": [
            {
                "id": "payment_deadline",
                "label": "Payment deadline",
                "patterns": ["days", "net ", "due within", "receipt of invoice"],
            },
            {
                "id": "disputed_invoice_process",
                "label": "Disputed invoice process",
                "patterns": ["undisputed invoice", "disputed invoice", "good faith dispute"],
            },
            {
                "id": "late_fee_language",
                "label": "Late fee language",
                "patterns": ["late fee", "interest", "overdue amount"],
            },
            {
                "id": "suspension_right",
                "label": "Suspension right",
                "patterns": ["suspend services", "suspension", "stop work"],
            },
            {
                "id": "cure_period",
                "label": "Cure period before enforcement",
                "patterns": ["notice", "cure period", "written notice"],
            },
        ],
        "acceptable_signals": [
            {
                "label": "Balanced payment timing",
                "detail": "Clause uses net-30 style timing or another commercially standard payment window.",
                "patterns": ["thirty (30) days", "30 days", "net 30", "within thirty days"],
                "weight": 1.2,
            },
            {
                "label": "Disputed invoice protection",
                "detail": "Only undisputed amounts are due, reducing unfair default risk.",
                "patterns": ["undisputed invoice", "undisputed amounts", "good faith dispute"],
                "weight": 1.0,
            },
            {
                "label": "Notice before suspension",
                "detail": "Suspension rights are paired with notice or a cure period.",
                "patterns": ["written notice", "notice and cure", "after notice", "cure period"],
                "weight": 0.8,
            },
        ],
        "caution_signals": [
            {
                "label": "Vague payment timing",
                "detail": "Payment obligation is unclear or tied to vendor process rather than objective timing.",
                "patterns": ["promptly", "standard billing process", "timely manner", "as invoiced"],
                "weight": 0.9,
            },
            {
                "label": "Unbounded late fee mechanics",
                "detail": "Late-payment consequences appear but without balanced limits or notice.",
                "patterns": ["interest accrues", "late fee", "overdue amount"],
                "weight": 0.6,
            },
        ],
        "red_flag_signals": [
            {
                "label": "Aggressive payment window",
                "detail": "Very short payment timing increases operational and default risk.",
                "patterns": ["seven (7) days", "7 days", "five (5) days", "5 days", "three (3) days"],
                "weight": 1.6,
            },
            {
                "label": "Immediate suspension right",
                "detail": "Vendor can suspend performance immediately for payment issues.",
                "patterns": ["immediately", "immediate suspension", "suspend services immediately"],
                "weight": 1.5,
            },
        ],
        "fallback_position": {
            "approve": "No change needed if invoice timing and dispute language stay clear.",
            "needs_review": "Define due date, disputed invoice handling, and notice/cure mechanics before enforcement.",
            "redline": "Request net-30 timing, undisputed-invoice language, and notice-and-cure before suspension.",
        },
    },
    "termination": {
        "display_name": "Termination",
        "description": "Evaluates termination triggers, cure periods, convenience rights, and exit symmetry.",
        "classification_keywords": ["terminate", "termination", "breach", "notice", "uncured", "for convenience"],
        "fields_to_extract": [
            {"id": "termination_trigger", "label": "Termination trigger", "patterns": ["material breach", "for convenience", "insolvency"]},
            {"id": "notice_requirement", "label": "Notice requirement", "patterns": ["written notice", "notice"]},
            {"id": "cure_period", "label": "Cure period", "patterns": ["cure period", "days after notice", "remains uncured"]},
            {"id": "mutuality", "label": "Mutuality of rights", "patterns": ["either party", "both parties", "customer has no comparable"]},
            {"id": "transition_support", "label": "Exit / transition support", "patterns": ["transition assistance", "wind-down", "return data"]},
        ],
        "acceptable_signals": [
            {
                "label": "Mutual breach termination",
                "detail": "Either party can terminate for material breach.",
                "patterns": ["either party may terminate", "either party can terminate", "material breach"],
                "weight": 1.2,
            },
            {
                "label": "Defined cure period",
                "detail": "Clause gives the other party time to cure before termination.",
                "patterns": ["thirty (30) days", "30 days", "fifteen (15) days", "15 days", "remains uncured"],
                "weight": 1.0,
            },
        ],
        "caution_signals": [
            {
                "label": "Subjective termination standard",
                "detail": "Termination standard relies on vague business judgment rather than objective breach events.",
                "patterns": ["if things do not work out", "in its discretion", "unsatisfactory", "deems appropriate"],
                "weight": 1.0,
            },
            {
                "label": "Missing exit mechanics",
                "detail": "Clause omits practical offboarding or transition steps.",
                "patterns": ["terminate this agreement"],
                "weight": 0.4,
            },
        ],
        "red_flag_signals": [
            {
                "label": "One-sided convenience termination",
                "detail": "Vendor can terminate for convenience without a comparable customer right.",
                "patterns": ["for convenience", "customer has no comparable termination right", "sole discretion"],
                "weight": 1.7,
            },
            {
                "label": "No cure before termination",
                "detail": "Termination appears immediate or lacks a cure mechanism for breach.",
                "patterns": ["immediately terminate", "without notice", "without cure"],
                "weight": 1.3,
            },
        ],
        "fallback_position": {
            "approve": "No change needed if termination remains mutual and tied to clear breach mechanics.",
            "needs_review": "Define objective triggers, notice, cure timing, and any practical transition obligations.",
            "redline": "Make convenience termination mutual or remove it, and add notice plus a cure period.",
        },
    },
    "liability": {
        "display_name": "Limitation of Liability",
        "description": "Evaluates liability caps, damage exclusions, and carve-outs for critical misconduct categories.",
        "classification_keywords": ["liability", "damages", "limit", "limitation", "disclaim", "consequential", "cap"],
        "fields_to_extract": [
            {"id": "liability_cap", "label": "Liability cap", "patterns": ["limited to", "liability cap", "fees paid"]},
            {"id": "damage_exclusions", "label": "Excluded damages", "patterns": ["consequential", "incidental", "special damages"]},
            {"id": "carve_outs", "label": "Carve-outs", "patterns": ["fraud", "willful misconduct", "confidentiality breach"]},
            {"id": "full_disclaimer", "label": "Full disclaimer", "patterns": ["disclaims all liability", "no liability whatsoever"]},
        ],
        "acceptable_signals": [
            {
                "label": "Defined liability cap",
                "detail": "Clause ties liability to fees paid or another clear cap metric.",
                "patterns": ["fees paid", "twelve (12) months", "12 months", "aggregate liability"],
                "weight": 1.1,
            },
            {
                "label": "Standard carve-outs",
                "detail": "Important misconduct categories are carved out from the cap.",
                "patterns": ["fraud", "willful misconduct", "confidentiality breaches", "gross negligence"],
                "weight": 1.0,
            },
        ],
        "caution_signals": [
            {
                "label": "Under-specified allocation",
                "detail": "Clause references law or norms rather than concrete liability mechanics.",
                "patterns": ["applicable law", "commercial norms", "as permitted by law"],
                "weight": 1.0,
            },
            {
                "label": "Partial structure without carve-outs",
                "detail": "Cap language appears, but essential exceptions are missing or unclear.",
                "patterns": ["limited to", "fees paid"],
                "weight": 0.5,
            },
        ],
        "red_flag_signals": [
            {
                "label": "Broad liability disclaimer",
                "detail": "Clause tries to eliminate nearly all vendor liability.",
                "patterns": ["disclaims all liability", "no liability whatsoever", "shall have no liability"],
                "weight": 1.8,
            },
            {
                "label": "Unlimited excluded damages imbalance",
                "detail": "Clause excludes core damages too broadly without balanced cap mechanics.",
                "patterns": ["including direct, indirect, and consequential damages", "all damages of any kind"],
                "weight": 1.3,
            },
        ],
        "fallback_position": {
            "approve": "No change needed if the cap and carve-outs stay balanced.",
            "needs_review": "Specify the cap basis, excluded damages, and carve-outs for critical misconduct categories.",
            "redline": "Replace any full disclaimer with a reasonable cap and explicit carve-outs for key risks.",
        },
    },
    "confidentiality": {
        "display_name": "Confidentiality",
        "description": "Evaluates scope of confidential information, permitted use, disclosure exceptions, and return or destruction obligations.",
        "classification_keywords": ["confidential", "confidentiality", "non-disclosure", "proprietary", "disclose"],
        "fields_to_extract": [
            {"id": "scope_definition", "label": "Definition of confidential information", "patterns": ["confidential information", "proprietary information"]},
            {"id": "permitted_use", "label": "Permitted use restriction", "patterns": ["solely for", "only for", "use of confidential information"]},
            {"id": "exceptions", "label": "Standard exceptions", "patterns": ["publicly available", "already known", "independently developed"]},
            {"id": "return_or_delete", "label": "Return or deletion obligation", "patterns": ["return", "destroy", "delete"]},
            {"id": "survival", "label": "Survival period", "patterns": ["survive", "years", "perpetual"]},
        ],
        "acceptable_signals": [
            {
                "label": "Clear use restriction",
                "detail": "Confidential information may only be used for the agreement purpose.",
                "patterns": ["solely for performing", "only for the purpose", "solely to perform"],
                "weight": 1.0,
            },
            {
                "label": "Standard exceptions included",
                "detail": "Clause includes customary exceptions like public information and independent development.",
                "patterns": ["publicly available", "already known", "independently developed", "rightfully received"],
                "weight": 1.0,
            },
            {
                "label": "Return or destruction obligation",
                "detail": "Clause addresses cleanup of confidential material at exit.",
                "patterns": ["return or destroy", "destroy upon request", "delete confidential information"],
                "weight": 0.8,
            },
        ],
        "caution_signals": [
            {
                "label": "Undefined scope or survival",
                "detail": "Confidentiality promise exists but scope or duration is unclear.",
                "patterns": ["confidential", "non-disclosure"],
                "weight": 0.5,
            },
            {
                "label": "Overbroad residual use concept",
                "detail": "Residual knowledge or broad internal use language may weaken protection.",
                "patterns": ["residuals", "retained in unaided memory"],
                "weight": 0.9,
            },
        ],
        "red_flag_signals": [
            {
                "label": "No exception structure",
                "detail": "Clause imposes blanket confidentiality without customary carve-outs or fairness limits.",
                "patterns": ["all information disclosed", "without exception", "in perpetuity"],
                "weight": 1.2,
            },
            {
                "label": "Broad vendor reuse right",
                "detail": "Clause allows reuse or disclosure beyond the contract purpose.",
                "patterns": ["for any purpose", "may use and disclose", "unrestricted use"],
                "weight": 1.6,
            },
        ],
        "fallback_position": {
            "approve": "No change needed if scope, exceptions, use restriction, and return mechanics remain balanced.",
            "needs_review": "Clarify scope, survival, standard exceptions, and cleanup obligations for confidential material.",
            "redline": "Limit use to contract performance, add standard exceptions, and remove broad reuse rights.",
        },
    },
    "data_privacy_security": {
        "display_name": "Data Privacy & Security",
        "description": "Evaluates handling of personal data, security controls, incident response, subcontracting, and deletion obligations.",
        "classification_keywords": ["personal data", "personal information", "security", "breach", "privacy", "subprocessor", "data protection"],
        "fields_to_extract": [
            {"id": "data_scope", "label": "Personal data scope", "patterns": ["personal data", "personal information", "customer data"]},
            {"id": "security_commitment", "label": "Security commitment", "patterns": ["industry standard", "reasonable security", "administrative, technical, and physical safeguards"]},
            {"id": "incident_notice", "label": "Security incident notice", "patterns": ["security incident", "breach", "notify", "without undue delay"]},
            {"id": "subprocessor_controls", "label": "Subprocessor controls", "patterns": ["subprocessor", "subcontractor", "third party processor"]},
            {"id": "deletion_return", "label": "Deletion or return", "patterns": ["delete", "return customer data", "destroy personal data"]},
        ],
        "acceptable_signals": [
            {
                "label": "Defined security safeguards",
                "detail": "Clause commits to concrete or standard security controls.",
                "patterns": ["reasonable security", "administrative, technical, and physical safeguards", "industry standard security"],
                "weight": 1.0,
            },
            {
                "label": "Breach notification commitment",
                "detail": "Security incidents must be disclosed promptly.",
                "patterns": ["without undue delay", "promptly notify", "security incident", "data breach"],
                "weight": 1.1,
            },
            {
                "label": "Deletion / return obligation",
                "detail": "Clause covers what happens to customer data after termination.",
                "patterns": ["delete customer data", "return customer data", "destroy personal data"],
                "weight": 0.9,
            },
        ],
        "caution_signals": [
            {
                "label": "Generic security promise",
                "detail": "Security commitment exists but is too generic to assess adequately.",
                "patterns": ["commercially reasonable security", "appropriate safeguards"],
                "weight": 0.8,
            },
            {
                "label": "Subprocessor ambiguity",
                "detail": "Subprocessor use is allowed but notice or flow-down obligations are unclear.",
                "patterns": ["subprocessor", "subcontractor"],
                "weight": 0.8,
            },
        ],
        "red_flag_signals": [
            {
                "label": "Broad data use right",
                "detail": "Vendor can use customer or personal data beyond service delivery.",
                "patterns": ["for any purpose", "for its own business purposes", "sell", "share personal information"],
                "weight": 1.7,
            },
        ],
        "fallback_position": {
            "approve": "No change needed if security, incident response, subprocessors, and deletion obligations stay clear.",
            "needs_review": "Clarify security standards, notification timing, subprocessors, and deletion/return obligations.",
            "redline": "Limit data use to service delivery, require prompt incident notice, and add deletion plus subprocessor controls.",
        },
    },
    "indemnity": {
        "display_name": "Indemnity",
        "description": "Evaluates indemnity scope, claim process, control of defense, and whether obligations are mutual or overly broad.",
        "classification_keywords": ["indemnify", "indemnification", "defend", "hold harmless", "third-party claim"],
        "fields_to_extract": [
            {"id": "covered_claims", "label": "Covered claims", "patterns": ["third-party claim", "claim arising from", "infringement"]},
            {"id": "defense_control", "label": "Defense control", "patterns": ["control the defense", "assume the defense"]},
            {"id": "cooperation", "label": "Cooperation obligation", "patterns": ["reasonable cooperation", "assist", "cooperate"]},
            {"id": "settlement_limits", "label": "Settlement limits", "patterns": ["may not settle", "without consent"]},
            {"id": "mutuality", "label": "Mutuality", "patterns": ["each party", "mutual indemnity"]},
        ],
        "acceptable_signals": [
            {
                "label": "Third-party claim scope",
                "detail": "Indemnity is tied to third-party claims rather than all losses of every kind.",
                "patterns": ["third-party claim", "third party claim"],
                "weight": 1.0,
            },
            {
                "label": "Defense process mechanics",
                "detail": "Clause addresses notice, defense control, and cooperation.",
                "patterns": ["prompt notice", "control the defense", "reasonable cooperation", "without consent"],
                "weight": 1.0,
            },
        ],
        "caution_signals": [
            {
                "label": "Process gaps",
                "detail": "Indemnity exists but notice, defense control, or settlement mechanics are underdeveloped.",
                "patterns": ["indemnify", "hold harmless"],
                "weight": 0.7,
            },
            {
                "label": "One-way commercial imbalance",
                "detail": "Only one party carries indemnity without clear justification.",
                "patterns": ["vendor shall indemnify", "customer shall indemnify"],
                "weight": 0.8,
            },
        ],
        "red_flag_signals": [
            {
                "label": "Overbroad first-party indemnity",
                "detail": "Clause sweeps in direct contract damages rather than discrete indemnified claims.",
                "patterns": ["any and all losses", "all claims, damages, and liabilities", "regardless of cause"],
                "weight": 1.5,
            },
            {
                "label": "Unlimited defense and settlement control",
                "detail": "One party controls defense or settlement without the other's consent protections.",
                "patterns": ["sole control", "without consent", "may settle any claim"],
                "weight": 1.3,
            },
        ],
        "fallback_position": {
            "approve": "No change needed if indemnity stays tied to third-party claims with clear process mechanics.",
            "needs_review": "Add notice, defense control, cooperation, and settlement protections to the indemnity clause.",
            "redline": "Narrow indemnity to specific third-party claims and add consent plus defense-control limits.",
        },
    },
}
