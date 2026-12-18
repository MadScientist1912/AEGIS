"use client";
import { useCallback, useEffect, useState } from "react";

type Repository = { id: string; role: string; requirement: string; licence: string; checkout_present: boolean; environment_present: boolean; revision: string | null };
type Report = { id: string; repository: string; created_at: string; state: string; reason?: string; result?: Record<string, unknown>; revision?: string };

async function request(path: string, post = false) {
  const response = await fetch("/api/v1" + path, { method: post ? "POST" : "GET", cache: "no-store",
    headers: post ? { "Idempotency-Key": crypto.randomUUID() } : {} });
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || "Integration request failed");
  return data.data;
}

export function Integrations() {
  const [repositories, setRepositories] = useState<Repository[]>([]);
  const [reports, setReports] = useState<Report[]>([]);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const [localAI, setLocalAI] = useState<{state:string; model:string; reports: {id:string;interpretation:unknown;deterministic_change_percent:string}[]} | null>(null);
  const refresh = useCallback(async () => { const data = await request("/integrations"); setRepositories(data.repositories); setReports(data.reports); }, []);
  useEffect(() => { refresh().catch(e => setError(e.message)); }, [refresh]);
  useEffect(() => { request("/ai/local").then(setLocalAI).catch(e => setError(e.message)); }, []);
  async function exerciseAI() {
    setBusy("Ollama"); setError("");
    try {
      const job = await request("/ai/local/exercise", true);
      for (let attempt=0; attempt<250; attempt++) {
        const state = await request("/jobs/" + job.id);
        if (state.state === "failed") throw new Error(state.error?.detail || "Local model exercise failed");
        if (state.state === "succeeded") { setLocalAI(await request("/ai/local")); return; }
        await new Promise(resolve => setTimeout(resolve, 1000));
      }
      throw new Error("Local model job is still running; refresh its status before retrying.");
    } catch(e) {setError(e instanceof Error ? e.message : "Local model exercise failed");}
    finally {setBusy("");}
  }
  async function exercise(ids: string[]) {
    setError("");
    try {
      for (const id of ids) {
        setBusy(id);
        const job = await request("/integrations/" + encodeURIComponent(id) + "/exercise", true);
        let finished = false;
        for (let attempt = 0; attempt < 180; attempt++) {
          const result = await request("/jobs/" + job.id);
          if (["succeeded", "failed", "cancelled"].includes(result.state)) { finished = true; break; }
          await new Promise(resolve => setTimeout(resolve, 1000));
        }
        await refresh();
        if (!finished) throw new Error("The job is still running. Check its status in the audit trail before retrying.");
      }
    } catch (e) { setError(e instanceof Error ? e.message : "Component exercise failed"); }
    finally { setBusy(""); }
  }
  const verified = repositories.filter(repo => [...reports].sort((a,b) => b.created_at.localeCompare(a.created_at)).find(r => r.repository === repo.id)?.state === "component_verified").length;
  return <div className="integration-workspace">
    <section className="panel integration-intro"><div><span className="overline">UPSTREAM RESEARCH TOOLKIT</span><h2>Ten repositories. One research workspace.</h2>
      <p>Exercise the installed components, inspect their outputs and track the exact source revision. These checks use synthetic inputs or local metadata. Full research workflows need the configuration listed for each tool.</p></div>
      <button className="button primary" disabled={!!busy || !repositories.length} onClick={() => exercise(repositories.map(r => r.id))}>{busy ? "Checking " + busy + "…" : "Exercise all repositories"}</button></section>
    <div className="context-strip"><b>{verified} / {repositories.length} latest component checks passed</b><span>Offline exercises · no provider requests · no orders</span></div>
    <section className="panel integration-card"><div className="integration-card-title"><h2>Local AI · Ollama</h2><span className="tag blue">{localAI?.state?.replaceAll("_"," ").toUpperCase() || "CHECKING"}</span></div>
      <p>{localAI?.model || "qwen3:4b"} · local inference. Exercise a synthetic revenue revision with exact evidence citations. Interpretations remain unreviewed and cannot submit orders.</p>
      <div className="market-attribution"><button className="button secondary" disabled={!!busy} onClick={() => request("/ai/local").then(setLocalAI).catch(e => setError(e.message))}>Refresh local model</button>
        <button className="button primary" disabled={!!busy || localAI?.state !== "ready"} onClick={exerciseAI}>{busy === "Ollama" ? "Running local research…" : "Exercise local research"}</button></div>
      {localAI?.reports?.length ? <details><summary>Inspect latest local interpretation</summary><pre>{JSON.stringify([...localAI.reports].reverse()[0],null,2)}</pre></details> : null}</section>
    {error && <div className="error-banner" role="alert">{error}<button className="text-button" onClick={() => refresh().catch(e => setError(e.message))}>Refresh status</button></div>}
    <div aria-live="polite" className="market-note">{busy && "Running " + busy + " in its own installed environment…"}</div>
    <div className="integration-grid">{repositories.map(repo => {
      const report = [...reports].filter(r => r.repository === repo.id).sort((a,b) => b.created_at.localeCompare(a.created_at))[0];
      return <section className="panel integration-card" key={repo.id}>
        <div className="integration-card-title"><h2>{repo.id}</h2><span className={"tag " + (report?.state === "component_verified" ? "blue" : "amber")}>{report?.state === "component_verified" ? "COMPONENT VERIFIED" : report ? "CHECK FAILED" : "NOT EXERCISED"}</span></div>
        <p>{repo.role}</p><dl><dt>Installed checkout / environment</dt><dd>{repo.checkout_present ? "Present" : "Missing"} / {repo.environment_present ? "Present" : "Missing"}</dd>
          <dt>Source revision</dt><dd className="mono">{repo.revision?.slice(0,12) || "Unavailable"}</dd><dt>Upstream licence</dt><dd>{repo.licence}</dd><dt>Research workflow needs</dt><dd>{repo.requirement}</dd></dl>
        <button className="button secondary" disabled={!!busy || !repo.environment_present} onClick={() => exercise([repo.id])}>Exercise component</button>
        {report && <details><summary>Inspect {report.state === "component_verified" ? "component output" : "failure"} · {new Date(report.created_at).toLocaleString("en-GB", {timeZone:"UTC"})} UTC</summary>
          <pre>{JSON.stringify(report.result || {reason:report.reason}, null, 2)}</pre><p>Recorded revision: {report.revision?.slice(0,12) || "Unknown"}</p></details>}
      </section>;
    })}</div>
    <p className="market-note">Component verification confirms the operation shown in the output. It does not validate live market coverage, strategy performance or a production trading integration. Upstream licence notices remain with each repository; data and model rights are separate.</p>
  </div>;
}
