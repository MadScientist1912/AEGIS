import type { components } from "./api-schema";

type Envelope = components["schemas"]["Envelope"];

/** Browser client for the same-origin proxy. Authentication stays on the Next server. */
export async function request(path: string, body?: unknown, method?: string): Promise<Envelope["data"]> {
  const response=await fetch("/api/v1"+path,{
    method:method||(body===undefined?"GET":"POST"),cache:"no-store",
    headers:{"Content-Type":"application/json","Idempotency-Key":crypto.randomUUID()},
    body:body===undefined?undefined:JSON.stringify(body),
  });
  const result=await response.json();
  if(!response.ok) throw new Error(result.detail||"The request could not be completed");
  return result.data??result;
}

/** Request bodies are generated from the implemented Pydantic/OpenAPI contracts. */
export const client={
  search:(body:components["schemas"]["Search"])=>request("/search",body),
  investigate:(body:components["schemas"]["Investigation"])=>request("/investigations",body),
  evaluatePolicy:(body:components["schemas"]["Policy"])=>request("/policy/evaluate",body),
  createExperiment:(body:components["schemas"]["Experiment"])=>request("/experiments",body),
  createSnapshot:(body:components["schemas"]["Snapshot"])=>request("/market/snapshots",body),
  decide:(body:components["schemas"]["Decision"])=>request("/paper/decisions",body),
  dispatch:(body:components["schemas"]["Dispatch"])=>request("/paper/dispatch",body),
};
