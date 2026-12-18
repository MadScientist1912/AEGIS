"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Archive, ArrowDownToLine, BookOpen, Check, ChevronRight, Clock3, FileText, Layers3, RefreshCw, Save, Search, ShieldCheck } from "lucide-react";
import { request } from "../lib/client";
import "./company-memory.css";

type Desk = "rates" | "credit";
type Mode = "source_as_of" | "system_as_of";
type Inventory = {
  cursor: number; head: number; watermark: number; indexed: number; query_only: number; pending: number;
  last_sync: string | null; access_epoch: number; amended: boolean; reconciliation_required?: boolean;
  collections: { id: string; title: string; read: string[]; train: string[]; removed: boolean }[];
};
type Citation = { id: string; anchor: string; effective_at: string; available_at: string; revision: number; sha256: string };
type Evidence = Citation & { indexed_at: string; received_at: string; content: unknown };
type Match = Citation & { title: string; excerpt: string };
type Limit = { usd: string; evidence_id: string } | null;
type Review = {
  current_limit: Limit; previous_limit: Limit; status: string; book_at: string | null; cutoff: string; mode: Mode;
  citations: Citation[]; positions: { position_id: string; instrument: string; quantity: string; status: string;
    value_usd: string | null; excess_usd: string | null; mark_at: string | null }[];
};
type Saved = { id: string; cutoff: string; mode: Mode };
type ModelCheck = { model: string; seconds: number; matched: boolean; fields: Record<string, boolean> };
type Study = {
  baseline: { count: number; mae_bp: number }; challenger: { count: number; mae_bp: number };
  holdout_count: number; manifest: { base_cutoff: string; refit_cutoff: string; evaluation_cutoff: string };
};
const money = (value: string | undefined | null) => value == null ? "—" :
  new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 }).format(Number(value));
const stamp = (at: string) => new Date(at).toISOString().replace("T", " ").slice(0, 19) + " UTC";
const statusNames: Record<string, string> = { over_limit: "Over limit", within_limit: "Within limit",
  missing_mark: "Missing mark", stale_mark: "Stale mark" };
const problem = (e: unknown) => e instanceof Error ? e.message : "The request could not be completed.";

async function company<T>(path: string, body?: unknown): Promise<T> {
  return await request("/company-memory" + path, body) as T;
}

export function CompanyMemory() {
  const [inventory, setInventory] = useState<Inventory | null>(null);
  const [desk, setDesk] = useState<Desk>("rates");
  const [mode, setMode] = useState<Mode>("source_as_of");
  const [clock, setClock] = useState("2026-12-04T15:00:00");
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const generation = useRef(0);
  const refresh = useCallback(async () => {
    const ticket = ++generation.current;
    try {
      const next = await company<Inventory>("/operator");
      if (ticket === generation.current) setInventory(next);
    } catch (e) {
      if (ticket === generation.current) { setInventory(null); setError(problem(e)); }
    }
  }, []);
  useEffect(() => {
    void refresh();
    const timer = window.setInterval(refresh, 5000);
    window.addEventListener("focus", refresh);
    return () => { generation.current++; clearInterval(timer); window.removeEventListener("focus", refresh); };
  }, [refresh]);
  async function operate(action: string) {
    setPending(true); setError("");
    try {
      if (action !== "sync") await company("/operator/change", { action });
      const state = await company<Inventory>("/operator");
      if (state.pending) await company("/operator/sync", { cursor: state.cursor, limit: 100 });
    } catch (e) { setError(problem(e)); }
    finally { await refresh(); setPending(false); }
  }
  const ratesPolicy = inventory?.collections.find(s => s.id === "rates-policy");
  const outcomes = inventory?.collections.find(s => s.id === "outcomes");
  const operatorBusy = pending || inventory?.reconciliation_required;
  const instant = Date.parse(clock + "Z");
  const cutoff = Number.isFinite(instant) ? new Date(instant).toISOString() : "";
  return <div className="cm-workspace">
    <section className="panel cm-controls" aria-label="Company replay controls">
      <div><span className="cm-kicker"><Layers3 size={15}/> Synthetic company replay</span>
        <div className="cm-desks" aria-label="Preview desk">{(["rates", "credit"] as Desk[]).map(d =>
          <button key={d} aria-pressed={desk === d} onClick={() => setDesk(d)}>{d === "rates" ? "Rates desk" : "Credit desk"}</button>)}</div>
      </div>
      <label>Evidence clock<select value={mode} onChange={e => setMode(e.target.value as Mode)}>
        <option value="source_as_of">Source history</option><option value="system_as_of">Known to this installation</option>
      </select></label>
      <label>Review cutoff (UTC)<input type="datetime-local" step="1" value={clock} onChange={e => setClock(e.target.value)}/></label>
    </section>
    {error && <p className="error-banner" role="alert">{error}</p>}
    {!cutoff && <p role="status" className="cm-empty">Enter a valid UTC time to open the desk review.</p>}
    {inventory?.reconciliation_required && <p role="status" className="error-banner">Access is suspended until this backup is reconciled with its original installation’s current permissions.</p>}
    {inventory && <details className="panel cm-operator" open={!inventory.cursor || undefined}>
      <summary><span><Archive size={17}/> Sample archive</span><small>{inventory.cursor} / {inventory.head} journal entries synced</small></summary>
      <p>Owner controls for the synthetic share, portfolio views and replay tape.</p>
      <div className="cm-counts"><span><b>{inventory.indexed}</b> indexed revisions</span><span><b>{inventory.query_only}</b> portfolio snapshots</span>
        <span><b>{inventory.pending}</b> pending</span><span>Snapshot watermark <b>{inventory.watermark}</b></span></div>
      <div className="cm-actions">
        <button className="button primary" disabled={operatorBusy || !inventory.pending} onClick={() => operate("sync")}><RefreshCw size={14}/>Sync sample archive</button>
        <button className="button secondary" disabled={operatorBusy || inventory.amended || ratesPolicy?.removed} onClick={() => operate("amend")}>Apply Rates amendment</button>
        <button className="button secondary" disabled={operatorBusy || ratesPolicy?.removed} onClick={() => operate(ratesPolicy?.read.includes("rates") ? "revoke_policy" : "grant_policy")}>
          {ratesPolicy?.read.includes("rates") ? "Revoke Rates policy access" : "Restore Rates policy access"}</button>
        <button className="button secondary" disabled={operatorBusy} onClick={() => operate(outcomes?.train.includes("rates") ? "withdraw_training" : "grant_training")}>
          {outcomes?.train.includes("rates") ? "Withdraw desk training rights" : "Grant desk training rights"}</button>
      </div>
    </details>}
    {!inventory && !error && <p role="status">Opening the sample archive…</p>}
    {pending && <p role="status">Applying the archive update…</p>}
    {inventory && !pending && cutoff && <DeskReview key={[desk, mode, cutoff, inventory.cursor, inventory.access_epoch].join("/")}
      desk={desk} mode={mode} cutoff={cutoff}/>}
  </div>;
}

function DeskReview({ desk, mode, cutoff }: { desk: Desk; mode: Mode; cutoff: string }) {
  const base = "/desks/" + desk;
  const params = "?" + new URLSearchParams({ cutoff, mode });
  const [review, setReview] = useState<Review | null>(null);
  const [saved, setSaved] = useState<Saved[]>([]);
  const [study, setStudy] = useState<Study | null>(null);
  const [modelCheck, setModelCheck] = useState<ModelCheck | null>(null);
  const [opened, setOpened] = useState<Review | null>(null);
  const [citation, setCitation] = useState<Evidence | null>(null);
  const [term, setTerm] = useState("");
  const [matches, setMatches] = useState<Match[]>([]);
  const [error, setError] = useState("");
  const [working, setWorking] = useState(false);
  const [notice, setNotice] = useState("");
  const evidenceSection = useRef<HTMLElement>(null);
  useEffect(() => { if (citation) evidenceSection.current?.focus(); }, [citation]);
  useEffect(() => {
    let active = true;
    Promise.all([company<Review>(base + "/review" + params), company<Saved[]>(base + "/reports"),
      company<{ latest: Study | null }>(base + "/studies")]).then(([answer, reports, studies]) => {
      if (active) { setReview(answer); setSaved(reports); setStudy(studies.latest); }
    }).catch(e => { if (active) setError(problem(e)); });
    return () => { active = false; };
  }, [base, params]);
  useEffect(() => {
    let active = true;
    setMatches([]);
    const timer = window.setTimeout(() => {
      company<Match[]>(base + "/search" + params + "&q=" + encodeURIComponent(term))
        .then(rows => { if (active) setMatches(rows); }).catch(e => { if (active) setError(problem(e)); });
    }, 150);
    return () => { active = false; clearTimeout(timer); };
  }, [term, base, params]);
  async function act(task: () => Promise<void>) {
    setWorking(true); setError(""); setNotice("");
    try { await task(); } catch (e) { setError(problem(e)); setOpened(null); setCitation(null); }
    finally { setWorking(false); }
  }
  const openCitation = (id: string) => act(async () => {
    setCitation(await company<Evidence>(base + "/evidence/" + encodeURIComponent(id) + params));
  });
  return <>
    {error && <p role="alert" className="error-banner">{error}</p>}
    {notice && <p role="status" className="cm-notice"><Check size={15}/>{notice}</p>}
    {review ? <section className="panel cm-section">
      <header><div><span className="cm-kicker"><ShieldCheck size={15}/> Desk review</span>
        <h2>Which positions exceed the hedge limit?</h2></div>
        <button className="button secondary" disabled={working || review.status !== "ready"} onClick={() => act(async () => {
          await company(base + "/reports", { cutoff, mode }); setSaved(await company<Saved[]>(base + "/reports")); setNotice("Desk review saved.");
        })}><Save size={14}/>Save review</button></header>
      <div className="cm-limits">{[["Previous day", review.previous_limit], ["At cutoff", review.current_limit]].map(([label, item]) => {
        const limit = item as Limit;
        return <div key={label as string}><small>{label as string}</small><strong>{money(limit?.usd)}</strong>
          {limit && <button onClick={() => openCitation(limit.evidence_id)} disabled={working}>Open policy <ChevronRight size={13}/></button>}</div>;
      })}</div>
      {review.status === "ready" ? <><p className="cm-caption">Absolute position value in USD · book as of {stamp(review.book_at!)} · marks expire after five minutes</p>
        <div className="cm-table"><table><thead><tr><th>Position</th><th>Quantity</th><th>Absolute value</th><th>Excess</th><th>Mark time (UTC)</th><th>Finding</th></tr></thead>
          <tbody>{review.positions.map(p => <tr key={p.position_id}><td><b>{p.instrument}</b><small>{p.position_id}</small></td><td>{p.quantity}</td>
            <td>{money(p.value_usd)}{p.value_usd!==null && Number(review.current_limit?.usd)>0 &&
              <span className="exposure-meter" title={((Number(p.value_usd)/Number(review.current_limit!.usd))*100).toFixed(1)+"% of desk limit"}>
                <i className={p.status==="over_limit"?"breach":""} style={{width:Math.min(100,100*Number(p.value_usd)/Number(review.current_limit!.usd))+"%"}}/>
              </span>}</td><td>{money(p.excess_usd)}</td><td>{p.mark_at?.slice(11, 19) ?? "—"}</td>
            <td><span className={"cm-finding " + p.status}>{statusNames[p.status]}</span></td></tr>)}</tbody></table></div></> :
        <p className="cm-empty">{review.status === "sync_pending" ? "Sync the sample archive to complete this desk review." :
          "There is insufficient eligible evidence at this cutoff for this desk. The review abstains."}</p>}
      {!!review.citations.length && <details><summary>Review evidence ({review.citations.length})</summary>
        <div className="cm-cites">{review.citations.map(c => <button key={c.id} disabled={working} onClick={() => openCitation(c.id)}><FileText size={14}/>{c.anchor} · v{c.revision}</button>)}</div></details>}
      {review.status === "ready" && <details><summary>Local AI comparison</summary>
        <p>Ask Ollama to identify the current policy, breaches and uncovered positions. AEGIS checks its answers against the calculation above.</p>
        <button className="button secondary" disabled={working} onClick={() => act(async () => {
          setModelCheck(null);
          setModelCheck(await company<ModelCheck>(base + "/model-check", { cutoff, mode }));
        })}>{working ? "Working…" : "Check with local model"}</button>
        {modelCheck && <p role="status">{modelCheck.model} matched {Object.values(modelCheck.fields).filter(Boolean).length} of 3 checks in {modelCheck.seconds}s.
          {" "}{!modelCheck.matched && "Review discrepancies against the cited evidence."}</p>}
      </details>}
    </section> : !error && <p role="status">Loading desk evidence…</p>}
    {citation && <section ref={evidenceSection} tabIndex={-1} className="panel cm-section" aria-label="Opened citation"><header><h2>{citation.anchor} · v{citation.revision}</h2>
      <button className="button secondary" onClick={() => setCitation(null)}>Close evidence</button></header>
      <p>Effective {stamp(citation.effective_at)} · available {stamp(citation.available_at)} · indexed {stamp(citation.indexed_at)}</p>
      <pre>{JSON.stringify(citation.content, null, 2)}</pre><details><summary>Revision digest</summary><code>{citation.sha256}</code></details>
    </section>}
    <div className="cm-pair"><section className="panel cm-section"><span className="cm-kicker"><Search size={15}/> Policy library</span><h2>Search desk policies</h2>
      <input aria-label="Search desk policies" placeholder="Search a title, clause or limit" value={term} onChange={e => setTerm(e.target.value)}/>
      <div className="cm-list">{matches.map(m => <button key={m.id} onClick={() => openCitation(m.id)}><span><b>{m.title} · v{m.revision}</b><small>{m.excerpt}</small></span><ChevronRight size={15}/></button>)}</div>
      {!matches.length && <p>No matching policy at this cutoff.</p>}
    </section><section className="panel cm-section"><span className="cm-kicker"><BookOpen size={15}/> Desk record</span><h2>Saved reviews</h2>
      {!saved.length && <p>Save a completed review to reopen its figures and export its evidence.</p>}
      {saved.map(r => <div className="cm-saved" key={r.id}><button disabled={working} onClick={() => act(async () => setOpened(await company<Review>(base + "/reports/" + r.id)))}>
        <Clock3 size={14}/>{stamp(r.cutoff)} · {r.id.slice(0, 6)}</button>
        <a aria-label="Download review JSON" download href={"/api/v1/company-memory" + base + "/reports/" + r.id + "/export"}><ArrowDownToLine size={16}/>JSON</a></div>)}
      {opened && <div><p>Frozen limit <b>{money(opened.current_limit?.usd)}</b> · {opened.positions.filter(p => p.status === "over_limit").length} over limit</p>
        <details><summary>Frozen review details</summary><pre>{JSON.stringify(opened, null, 2)}</pre></details></div>}
    </section></div>
    {desk === "rates" && <section className="panel cm-section"><header><div><span className="cm-kicker">Research · synthetic execution costs</span>
      <h2>Does fitting later desk outcomes reduce forecast error?</h2></div>
      <button className="button secondary" disabled={working} onClick={() => act(async () => setStudy(await company<Study>(base + "/studies", {})))}>Compare fits</button></header>
      {study ? <><div className="cm-limits"><div><small>Historical fit · {study.baseline.count} examples</small><strong>{study.baseline.mae_bp.toFixed(3)} <em>bp MAE</em></strong></div>
        <div><small>Challenger · {study.challenger.count} examples</small><strong>{study.challenger.mae_bp.toFixed(3)} <em>bp MAE</em></strong></div></div>
        <p>Both fits used the same {study.holdout_count} later observations for evaluation. Lower mean absolute error is better. Research only.</p>
        <details><summary>Training rights, cutoffs and source revisions</summary><pre>{JSON.stringify(study.manifest, null, 2)}</pre></details></> :
        <p>Fit the historical baseline and a challenger using matured outcomes with explicit training rights. Both are scored on the same later period.</p>}
    </section>}
  </>;
}
