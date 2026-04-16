import type { VerifyResponse } from "./types";

const API_BASE_URL = "http://localhost:8000/api";

export async function fetchSamples(): Promise<Record<string, string>> {
  const response = await fetch(`${API_BASE_URL}/samples`);
  if (!response.ok) {
    throw new Error("Failed to load sample clauses.");
  }
  return response.json();
}

export async function verifyDocument(documentText: string): Promise<VerifyResponse> {
  const response = await fetch(`${API_BASE_URL}/verify`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({
      document_text: documentText,
      use_llm_extraction: true,
      jurisdiction: "california"
    })
  });

  if (!response.ok) {
    throw new Error("Verification request failed.");
  }

  return response.json();
}
