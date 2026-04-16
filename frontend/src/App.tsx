import { useEffect, useMemo, useState } from "react";
import type { CSSProperties } from "react";
import { fetchSamples, verifyDocument } from "./api";
import type { Citation, ExtractedClause, GraphEdge, VerificationIssue, VerifyResponse } from "./types";

const defaultPrompt =
  "Paste limitation of liability, indemnity, termination, and confidentiality clauses separated by blank lines, or use the upcoming upload flow once document parsing is enabled.";

const workflowBlueprint = [
  {
    id: "intake",
    title: "Clause intake",
    description: "Capture the clause set and normalize it into a contract-ready verification input."
  },
  {
    id: "extract",
    title: "Extraction agent",
    description: "Turn each clause into structured facts the backend can compare across the agreement."
  },
  {
    id: "graph",
    title: "Relationship graph",
    description: "Map how indemnity, liability, confidentiality, and termination interact."
  },
  {
    id: "verify",
    title: "Risk verification",
    description: "Run rule checks, relationship review, and jurisdiction overlays to detect issues."
  },
  {
    id: "cite",
    title: "Grounding and sources",
    description: "Validate the flagged risks and attach supporting citations for review."
  }
];

function App() {
  const [samples, setSamples] = useState<Record<string, string>>({});
  const [selectedSample, setSelectedSample] = useState("Custom");
  const [documentText, setDocumentText] = useState("");
  const [result, setResult] = useState<VerifyResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    fetchSamples()
      .then((data) => setSamples(data))
      .catch(() => setError("Could not load sample clauses from the backend."));
  }, []);

  useEffect(() => {
    if (selectedSample === "Custom") {
      return;
    }
    setDocumentText(samples[selectedSample] ?? "");
  }, [samples, selectedSample]);

  async function handleVerify() {
    if (!documentText.trim()) {
      setError("Paste at least one clause before running verification.");
      return;
    }

    setLoading(true);
    setError("");

    try {
      const response = await verifyDocument(documentText);
      setResult(response);
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Something went wrong.");
    } finally {
      setLoading(false);
    }
  }

  const uniqueSources = useMemo(() => collectSources(result?.issues ?? []), [result]);
  const severityCounts = useMemo(() => getSeverityCounts(result?.issues ?? []), [result]);
  const riskScore = useMemo(() => calculateRiskScore(result?.issues ?? []), [result]);
  const clauseBreakdown = useMemo(() => buildClauseBreakdown(result?.clauses ?? []), [result]);
  const workflowSteps = useMemo(
    () => buildWorkflowSteps(result, severityCounts.high, uniqueSources.length),
    [result, severityCounts.high, uniqueSources.length]
  );

  return (
    <div className="page-shell">
      <header className="topbar single-header">
        <div className="brand-lockup">
          <div className="brand-mark" aria-hidden="true">
            <span />
            <span />
            <span />
          </div>
          <div className="brand-copy">
            <h1>Interstice</h1>
            <p className="brand-tagline">where contract risk lives between the lines</p>
          </div>
        </div>
      </header>

      <section className="hero-panel combined-hero">
        <div className="hero-copy hero-full">
          <p className="eyebrow">Contract Risk Verification</p>
          <h2>From raw clauses to review-ready risk signals.</h2>
          <p className="hero-text">
            Interstice helps the internal teams see how clauses behave together across the agreement. Start by entering clauses
            or, soon, uploading a full document for automatic parsing. The system then surfaces risk score,
            subsections, relationship signals, workflow progress, and cited support in one review flow.
          </p>
          <p className="hero-support">{defaultPrompt}</p>
          <div className="hero-stats">
            <MetricCard label="Scope" value="4 Clause Types" hint="Liability, indemnity, termination, confidentiality" />
            <MetricCard label="Output" value="Risk + Sources" hint="Structured issues, workflow view, citations" />
          </div>
        </div>
      </section>

      <section className="intake-grid">
        <div className="panel input-panel">
          <div className="panel-header">
            <div>
              <h2>Enter clauses</h2>
              <p className="panel-copy">Paste the clauses you want the system to evaluate together.</p>
            </div>
            <select
              className="sample-select"
              value={selectedSample}
              onChange={(event) => {
                setSelectedSample(event.target.value);
                if (event.target.value === "Custom") {
                  setDocumentText("");
                }
              }}
            >
              <option value="Custom">Custom</option>
              {Object.keys(samples).map((sampleName) => (
                <option key={sampleName} value={sampleName}>
                  {sampleName}
                </option>
              ))}
            </select>
          </div>

          <textarea
            className="document-input"
            value={documentText}
            onChange={(event) => setDocumentText(event.target.value)}
            placeholder="Paste clauses here..."
          />

          <div className="panel-actions">
            <button className="primary-button" onClick={handleVerify} disabled={loading}>
              {loading ? "Running verification..." : "Analyze contract risk"}
            </button>
            <p className="helper-text">Separate each clause with a blank line for the cleanest verification pass.</p>
          </div>

          {error ? <div className="error-banner">{error}</div> : null}
        </div>

        <div className="panel upload-panel">
          <div className="upload-badge">Coming soon</div>
          <h2>Upload full document</h2>
          <p className="panel-copy">
            This section is reserved for automatic parsing. The next version will ingest a contract file, split it into
            clauses, and route them directly into the same verification workflow.
          </p>
          <div className="upload-preview">
            <div className="upload-icon" aria-hidden="true">
              <span />
              <span />
            </div>
            <div>
              <strong>Auto parsing pipeline</strong>
              <p>Document upload, section detection, clause extraction, and verification handoff.</p>
            </div>
          </div>
        </div>
      </section>

      <section className="dashboard-grid">
        <div className="panel spotlight-panel">
          <div className="panel-header">
            <div>
              <h2>Risk score</h2>
              <p className="panel-copy">A simple top-line signal for the current agreement state.</p>
            </div>
          </div>

          {result ? (
            <div className="risk-spotlight">
              <div className="score-ring-wrap">
                <div
                  className="score-ring"
                  style={
                    {
                      "--score": `${riskScore}`,
                      "--ring-accent": getRiskAccent(riskScore)
                    } as CSSProperties
                  }
                >
                  <div className="score-core">
                    <strong>{riskScore}</strong>
                    <span>/100</span>
                  </div>
                </div>
              </div>

              <div className="risk-summary">
                <div className="metrics-strip">
                  <MetricCard label="Issues" value={String(result.issues.length)} hint="Total risks flagged" />
                  <MetricCard label="High" value={String(severityCounts.high)} hint="Immediate review" />
                  <MetricCard label="Sources" value={String(uniqueSources.length)} hint="Citations gathered" />
                </div>
                <p className="summary-copy">
                  {describeRisk(riskScore, severityCounts.high, result.issues.length)}
                </p>
              </div>
            </div>
          ) : (
            <EmptyState
              title="Risk score will appear here"
              description="Run verification to generate a top-line contract risk score and summary."
            />
          )}
        </div>

        <div className="panel subsection-panel">
          <div className="panel-header">
            <div>
              <h2>Clause subsections</h2>
              <p className="panel-copy">Each family is visualized as part of the overall contract picture.</p>
            </div>
          </div>
          {result ? (
            <ClauseBreakdown clauses={result.clauses} clauseBreakdown={clauseBreakdown} />
          ) : (
            <EmptyState
              title="Clause map waiting on input"
              description="Once the backend returns extracted clauses, the subsection view will populate."
            />
          )}
        </div>
      </section>

      <section className="dashboard-grid">
        <div className="panel graph-panel">
          <div className="panel-header">
            <div>
              <h2>Relationship visualization</h2>
              <p className="panel-copy">A lightweight graph shows which clauses should be checked together.</p>
            </div>
          </div>
          {result ? (
            <RelationshipGraph clauses={result.clauses} edges={result.graph_edges} />
          ) : (
            <EmptyState
              title="Graph will render after analysis"
              description="The system builds clause nodes and edges after extraction and verification."
            />
          )}
        </div>

        <div className="panel issue-panel">
          <div className="panel-header">
            <div>
              <h2>Detected issues</h2>
              <p className="panel-copy">Structured issue cards with severity, rationale, and suggested fixes.</p>
            </div>
          </div>
          {result ? (
            <IssuesPanel issues={result.issues} />
          ) : (
            <EmptyState
              title="Issue cards will appear here"
              description="The backend returns issue-first outputs rather than unstructured chatbot text."
            />
          )}
        </div>
      </section>

      {result ? (
        <>
          <section className="full-width-grid">
            <div className="panel workflow-panel">
              <div className="panel-header">
                <div>
                  <h2>Agent workflow steps</h2>
                  <p className="panel-copy">
                    This section shows the visible workflow behind the verification pipeline after the analysis has
                    completed.
                  </p>
                </div>
              </div>
              <WorkflowPanel steps={workflowSteps} />
            </div>
          </section>

          <section className="full-width-grid">
            <div className="panel insights-panel">
              <div className="panel-header">
                <div>
                  <h2>Relationship notes</h2>
                  <p className="panel-copy">Narrative insights generated from the current clause set.</p>
                </div>
              </div>
              <InsightsPanel insights={result.relationship_insights} />
            </div>
          </section>

          <section className="full-width-grid">
            <div className="panel sources-panel">
              <div className="panel-header">
                <div>
                  <h2>Cited sources</h2>
                  <p className="panel-copy">Every cited support item is collected here for reviewer confidence.</p>
                </div>
              </div>
              <SourcesPanel citations={uniqueSources} />
            </div>
          </section>
        </>
      ) : null}
    </div>
  );
}

function MetricCard({ label, value, hint }: { label: string; value: string; hint: string }) {
  return (
    <div className="metric-card">
      <span>{label}</span>
      <strong>{value}</strong>
      <small>{hint}</small>
    </div>
  );
}

function SeverityPill({ severity }: { severity: string }) {
  return <span className={`risk-pill risk-${severity.toLowerCase()}`}>{formatLabel(severity)}</span>;
}

function ClauseBreakdown({
  clauses,
  clauseBreakdown
}: {
  clauses: ExtractedClause[];
  clauseBreakdown: Array<{ type: string; count: number; risk: string }>;
}) {
  return (
    <div className="subsection-layout">
      <div className="subsection-cards">
        {clauseBreakdown.map((entry) => (
          <article key={entry.type} className="subsection-card">
            <div className="subsection-topline">
              <span className="subsection-label">{formatLabel(entry.type)}</span>
              <SeverityPill severity={entry.risk} />
            </div>
            <strong>{entry.count}</strong>
            <p>{entry.count === 1 ? "Clause in this category" : "Clauses in this category"}</p>
          </article>
        ))}
      </div>

      <div className="table-shell">
        <table>
          <thead>
            <tr>
              <th>Clause</th>
              <th>Type</th>
              <th>Risk</th>
              <th>Signal</th>
            </tr>
          </thead>
          <tbody>
            {clauses.map((clause) => (
              <tr key={clause.clause_id}>
                <td>{clause.clause_id}</td>
                <td>{formatLabel(clause.clause_type)}</td>
                <td>{formatLabel(clause.risk_type)}</td>
                <td>{clause.obligation}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function IssuesPanel({ issues }: { issues: VerificationIssue[] }) {
  if (!issues.length) {
    return (
      <EmptyState
        title="No issues detected"
        description="The current set of clauses looks internally consistent under this verification pass."
      />
    );
  }

  return (
    <div className="issue-list">
      {issues.map((issue) => (
        <article key={`${issue.issue_code}-${issue.clause_ids.join("-")}`} className="issue-card">
          <div className="issue-topline">
            <SeverityPill severity={issue.severity} />
            <span className="issue-code">{formatLabel(issue.issue_code)}</span>
          </div>
          <h3>{issue.issue}</h3>
          <p>{issue.reason}</p>
          <p className="issue-meta">
            <strong>Clauses:</strong> {issue.clauses_involved.join(" + ")}
          </p>
          <p className="issue-meta">
            <strong>Validated by:</strong> {issue.validation_layers.map(formatLabel).join(", ")}
          </p>
          <p className="issue-fix">
            <strong>Suggested fix:</strong> {issue.suggested_fix}
          </p>
        </article>
      ))}
    </div>
  );
}

function WorkflowPanel({
  steps
}: {
  steps: Array<{ id: string; title: string; description: string; status: string; detail: string }>;
}) {
  return (
    <div className="workflow-list">
      {steps.map((step, index) => (
        <article key={step.id} className={`workflow-card workflow-${step.status}`}>
          <div className="workflow-index">{String(index + 1).padStart(2, "0")}</div>
          <div className="workflow-copy">
            <div className="workflow-topline">
              <h3>{step.title}</h3>
              <span className={`workflow-status status-${step.status}`}>{formatLabel(step.status)}</span>
            </div>
            <p>{step.description}</p>
            <small>{step.detail}</small>
          </div>
        </article>
      ))}
    </div>
  );
}

function SourcesPanel({ citations }: { citations: Citation[] }) {
  if (!citations.length) {
    return (
      <EmptyState
        title="No citations attached"
        description="Citations will appear here whenever the verification engine returns grounded source support."
      />
    );
  }

  return (
    <ol className="sources-list simple-sources">
      {citations.map((citation, index) => (
        <li key={`${citation.title}-${citation.source_url}`} className="source-entry">
          <span className="source-index">[{index + 1}]</span>
          <span className="source-text">
            <strong>{citation.title}</strong>
            {citation.excerpt ? `, ${citation.excerpt}` : ", Supporting source attached."}
            {citation.source_url ? (
              <>
                {" "}
                <a href={citation.source_url} target="_blank" rel="noreferrer">
                  cited source
                </a>
              </>
            ) : (
              <>
                {" "}
                <span className="source-note">(internal guidance reference)</span>
              </>
            )}
          </span>
        </li>
      ))}
    </ol>
  );
}

function RelationshipGraph({
  clauses,
  edges
}: {
  clauses: ExtractedClause[];
  edges: GraphEdge[];
}) {
  if (!clauses.length) {
    return (
      <EmptyState
        title="No clause graph yet"
        description="The graph becomes visible after the backend extracts clause structure."
      />
    );
  }

  const width = Math.max(620, clauses.length * 160);
  const spacing = width / (clauses.length + 1);
  const nodeY = 174;
  const positions = clauses.map((clause, index) => ({
    clause,
    x: spacing * (index + 1),
    y: nodeY
  }));
  const lookup = new Map(positions.map((item) => [item.clause.clause_id, item]));
  const clauseTypeLookup = new Map(clauses.map((clause) => [clause.clause_id, formatLabel(clause.clause_type)]));

  return (
    <div className="graph-shell">
      <svg viewBox={`0 0 ${width} 290`} className="graph-svg" role="img" aria-label="Contract relationship graph">
        <defs>
          <marker id="arrowhead" markerWidth="10" markerHeight="7" refX="8" refY="3.5" orient="auto">
            <polygon points="0 0, 10 3.5, 0 7" fill="#21c7c7" />
          </marker>
        </defs>

        {edges.map((edge, index) => {
          const source = lookup.get(edge.source);
          const target = lookup.get(edge.target);

          if (!source || !target) {
            return null;
          }

          const curveHeight = 72 + index * 14;
          const path = `M ${source.x} ${source.y - 28} C ${source.x} ${curveHeight}, ${target.x} ${curveHeight}, ${target.x} ${target.y - 28}`;
          const midX = (source.x + target.x) / 2;

          return (
            <g key={`${edge.source}-${edge.target}-${edge.edge_type}`}>
              <path className="graph-edge" d={path} markerEnd="url(#arrowhead)" />
              <text x={midX} y={curveHeight - 10} className="graph-edge-label" textAnchor="middle">
                {formatLabel(edge.edge_type)}
              </text>
            </g>
          );
        })}

        {positions.map(({ clause, x, y }) => (
          <g key={clause.clause_id}>
            <circle className="graph-node" cx={x} cy={y} r="36" />
            <text x={x} y={y - 2} textAnchor="middle" className="graph-node-title">
              {formatNodeLabel(clause.clause_type)}
            </text>
            <text x={x} y={y + 16} textAnchor="middle" className="graph-node-subtitle">
              {clause.clause_id.replace("clause_", "Clause ")}
            </text>
          </g>
        ))}
      </svg>

      <div className="graph-legend">
        {edges.length ? (
          edges.map((edge) => (
            <div key={`${edge.source}-${edge.target}-${edge.edge_type}`} className="legend-item">
              <strong>{clauseTypeLookup.get(edge.source) ?? edge.source}</strong>
              <span>{formatLabel(edge.edge_type)}</span>
              <strong>{clauseTypeLookup.get(edge.target) ?? edge.target}</strong>
            </div>
          ))
        ) : (
          <p className="graph-empty-copy">No cross-clause links were created for this input.</p>
        )}
      </div>
    </div>
  );
}

function InsightsPanel({ insights }: { insights: string[] }) {
  if (!insights.length) {
    return (
      <EmptyState
        title="No relationship notes"
        description="The engine did not find additional cross-clause observations for this set."
      />
    );
  }

  return (
    <ul className="insight-list">
      {insights.map((insight) => (
        <li key={insight}>{insight}</li>
      ))}
    </ul>
  );
}

function EmptyState({ title, description }: { title: string; description: string }) {
  return (
    <div className="empty-state">
      <h3>{title}</h3>
      <p>{description}</p>
    </div>
  );
}

function calculateRiskScore(issues: VerificationIssue[]) {
  if (!issues.length) {
    return 12;
  }

  const weightedScore = issues.reduce((total, issue) => {
    if (issue.severity === "HIGH") {
      return total + 28;
    }
    if (issue.severity === "MEDIUM") {
      return total + 16;
    }
    return total + 8;
  }, 0);

  return Math.min(98, weightedScore);
}

function getSeverityCounts(issues: VerificationIssue[]) {
  return issues.reduce(
    (counts, issue) => {
      const key = issue.severity.toLowerCase() as "high" | "medium" | "low";
      counts[key] += 1;
      return counts;
    },
    { high: 0, medium: 0, low: 0 }
  );
}

function buildClauseBreakdown(clauses: ExtractedClause[]) {
  const grouped = new Map<string, { count: number; risk: string }>();

  clauses.forEach((clause) => {
    const current = grouped.get(clause.clause_type) ?? { count: 0, risk: "LOW" };
    current.count += 1;
    current.risk = pickHigherSeverity(current.risk, clause.risk_type.toUpperCase());
    grouped.set(clause.clause_type, current);
  });

  return Array.from(grouped.entries()).map(([type, values]) => ({
    type,
    count: values.count,
    risk: values.risk
  }));
}

function buildWorkflowSteps(result: VerifyResponse | null, highSeverityCount: number, sourceCount: number) {
  return workflowBlueprint.map((step) => {
    if (!result) {
      return {
        ...step,
        status: "pending",
        detail: "Waiting for contract text and verification output."
      };
    }

    if (step.id === "intake") {
      return {
        ...step,
        status: "complete",
        detail: `${result.clauses.length} clause${result.clauses.length === 1 ? "" : "s"} prepared for review.`
      };
    }

    if (step.id === "extract") {
      return {
        ...step,
        status: "complete",
        detail: `${result.clauses.length} structured clause record${result.clauses.length === 1 ? "" : "s"} created.`
      };
    }

    if (step.id === "graph") {
      return {
        ...step,
        status: result.graph_edges.length ? "complete" : "active",
        detail: `${result.graph_edges.length} relationship edge${result.graph_edges.length === 1 ? "" : "s"} mapped.`
      };
    }

    if (step.id === "verify") {
      return {
        ...step,
        status: result.issues.length ? "active" : "complete",
        detail: `${result.issues.length} issue${result.issues.length === 1 ? "" : "s"} flagged, ${highSeverityCount} high severity.`
      };
    }

    return {
      ...step,
      status: sourceCount ? "complete" : "active",
      detail: `${sourceCount} citation${sourceCount === 1 ? "" : "s"} attached to support the review.`
    };
  });
}

function collectSources(issues: VerificationIssue[]) {
  const seen = new Map<string, Citation>();

  issues.forEach((issue) => {
    issue.citations.forEach((citation) => {
      const key = `${citation.title}-${citation.source_url}`;
      if (!seen.has(key)) {
        seen.set(key, citation);
      }
    });
  });

  return Array.from(seen.values());
}

function pickHigherSeverity(left: string, right: string) {
  const order = ["LOW", "MEDIUM", "HIGH"];
  return order.indexOf(right) > order.indexOf(left) ? right : left;
}

function getRiskAccent(score: number) {
  if (score >= 70) {
    return "#ff6f61";
  }
  if (score >= 35) {
    return "#ffb347";
  }
  return "#21c7c7";
}

function describeRisk(score: number, highSeverityCount: number, issueCount: number) {
  if (!issueCount) {
    return "No material cross-clause inconsistencies were detected in this pass, so the agreement currently reads as relatively stable.";
  }

  if (score >= 70) {
    return `${highSeverityCount} high-severity issue${highSeverityCount === 1 ? "" : "s"} are pushing this contract into a high-risk state and likely require legal review.`;
  }

  if (score >= 35) {
    return "The contract shows moderate relationship-level risk, with issues that should be tightened before approval.";
  }

  return "The contract has a limited number of flagged issues, but it still benefits from review and supporting citations.";
}

function formatLabel(value: string) {
  return value.replace(/_/g, " ").replace(/\b\w/g, (match: string) => match.toUpperCase());
}

function formatShortLabel(value: string) {
  return formatLabel(value)
    .split(" ")
    .map((part) => part.slice(0, 8))
    .join(" ");
}

function formatNodeLabel(value: string) {
  const parts = formatLabel(value).split(" ");
  return parts.length > 1 ? `${parts[0].slice(0, 8)} ${parts[1].slice(0, 8)}` : parts[0].slice(0, 10);
}

export default App;
