export type ExtractedParties = {
  obligated: string[];
  benefited: string[];
};

export type ExtractedClause = {
  clause_id: string;
  clause_text: string;
  clause_type: string;
  parties_involved: ExtractedParties;
  obligation: string;
  risk_type: string;
  attributes: Record<string, unknown>;
  playbook_view: Record<string, string>;
};

export type GraphNode = {
  id: string;
  type: string;
  clause_type?: string | null;
  label: string;
  attributes: Record<string, unknown>;
};

export type GraphEdge = {
  source: string;
  target: string;
  edge_type: string;
  detail: string;
};

export type VerificationIssue = {
  issue_code: string;
  issue: string;
  severity: string;
  clauses_involved: string[];
  clause_ids: string[];
  reason: string;
  relationship_type: string;
  suggested_fix: string;
  confidence: string;
  citations: Citation[];
  validation_layers: string[];
};

export type Citation = {
  title: string;
  source_type: string;
  source_url: string;
  excerpt: string;
  jurisdiction: string;
};

export type VerifyResponse = {
  clauses: ExtractedClause[];
  graph_nodes: GraphNode[];
  graph_edges: GraphEdge[];
  relationship_insights: string[];
  issues: VerificationIssue[];
};
