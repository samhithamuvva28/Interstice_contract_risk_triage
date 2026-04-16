from __future__ import annotations

import pandas as pd
import streamlit as st

from pipeline import verify_document
from samples import SAMPLE_CLAUSES


def summarize_key_attribute(clause: dict) -> str:
    attrs = clause["attributes"]
    if clause["clause_type"] == "liability":
        return "capped" if attrs.get("capped") else "uncapped"
    if clause["clause_type"] == "indemnity":
        return "broad" if attrs.get("broad_obligation") else "scoped"
    if clause["clause_type"] == "termination":
        return "convenience" if attrs.get("termination_for_convenience") else "breach"
    if clause["clause_type"] == "confidentiality":
        return "time-limited" if attrs.get("time_limited") else "indefinite/unclear"
    return "n/a"


st.set_page_config(page_title="Contract Consistency & Verification Engine", layout="wide")

st.title("Contract Consistency & Verification Engine")
st.caption("Paste liability, indemnity, termination, and confidentiality clauses to detect cross-clause inconsistencies and risk propagation.")

sample_name = st.selectbox("Choose a sample scenario", ["Custom"] + list(SAMPLE_CLAUSES.keys()), index=0)
default_text = SAMPLE_CLAUSES[sample_name] if sample_name != "Custom" else ""

document_text = st.text_area(
    "Paste clauses separated by a blank line",
    value=default_text,
    height=300,
    placeholder="Paste one clause per block...",
)

analyze = st.button("Verify contract consistency", type="primary", use_container_width=True)

if analyze:
    if not document_text.strip():
        st.warning("Paste at least one clause before running verification.")
    else:
        result = verify_document(document_text)
        clauses = result["clauses"]
        issues = result["issues"]

        if not clauses:
            st.warning("No clauses were detected. Separate clauses with a blank line.")
        else:
            clause_rows = []
            for clause in clauses:
                attrs = clause["attributes"]
                clause_rows.append(
                    {
                        "Clause": clause["clause_id"],
                        "Type": clause["clause_type"],
                        "Mutual": attrs.get("mutual"),
                        "One-sided": attrs.get("one_sided"),
                        "Key Attribute": summarize_key_attribute(clause),
                        "Risk Type": clause["risk_type"],
                    }
                )

            issue_rows = []
            for issue in issues:
                issue_rows.append(
                    {
                        "Issue": issue["issue"],
                        "Severity": issue["severity"],
                        "Clauses": ", ".join(issue["clauses_involved"]),
                        "Confidence": issue["confidence"],
                    }
                )

            left, right = st.columns([1.1, 1.4])

            with left:
                st.subheader("Clause Table")
                st.dataframe(pd.DataFrame(clause_rows), use_container_width=True, hide_index=True)

                st.subheader("Relationship Insights")
                if result["relationship_insights"]:
                    for insight in result["relationship_insights"]:
                        st.markdown(f"- {insight}")
                else:
                    st.write("No relationship insights detected yet.")

                with st.expander("Graph Edges"):
                    st.json(result["graph_edges"])

            with right:
                st.subheader("Issues Panel")
                if issue_rows:
                    st.dataframe(pd.DataFrame(issue_rows), use_container_width=True, hide_index=True)
                    for issue in issues:
                        with st.container(border=True):
                            st.markdown(f"**{issue['issue']}**")
                            st.write(f"Severity: {issue['severity']}")
                            st.write(f"Clauses involved: {', '.join(issue['clause_ids'])}")
                            st.write(issue["reason"])
                            st.caption(issue["suggested_fix"])
                else:
                    st.success("No cross-clause issues were detected in this set.")

            st.subheader("Clause Extractions")
            for clause in clauses:
                with st.expander(f"{clause['clause_id']} | {clause['clause_type']}"):
                    st.write(clause["clause_text"])
                    st.markdown("**Playbook View**")
                    st.json(clause["playbook_view"])
                    st.markdown("**Extracted JSON**")
                    st.json(clause)

with st.sidebar:
    st.markdown("### Demo notes")
    st.write("This version focuses on four clause families and cross-clause verification.")
    st.write("The main output is structured issues, not isolated clause decisions.")
    st.write("Use the sample scenarios for a fast demo backup.")
