"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { WorkspaceHeader, WorkspaceSidebar, routeFor, viewFor, type View } from "./workspace-shell";
import { isFirstVisit, WorkspaceTour } from "./workspace-tour";
import { CompanyMemory } from "./company-memory";
import { FinancialBrain } from "./financial-brain";
import { DayTrading } from "./day-trading";
import { StrategyLab } from "./strategy-lab";
import { Integrations } from "./integrations";
import { MarketCharts } from "./market-charts";
import type { ECharts } from "echarts";
import { Activity, ArrowUpRight, BookOpen, Boxes, Check, ChevronDown, ChevronRight, CircleHelp,
  Clock3, Database, FileText, FlaskConical, Globe2, Layers3, LayoutDashboard, Link2, Loader2,
  Menu, PanelRightClose, Play, Plus, Radio, Search, Settings2, Shield, ShieldCheck, Square,
  Terminal, Wallet, X, Zap, Download, Moon, Sun, AlertTriangle, History } from "lucide-react";

type RecordValue = { [key: string]: any }; // Persisted heterogeneous domain envelopes, rendered by their record type.
const money = (v: unknown) => new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", minimumFractionDigits: 2 }).format(Number(v || 0));
const number = (v: unknown, places=2) => Number(v || 0).toLocaleString("en-US", { maximumFractionDigits: places });
const time = (v: string | undefined) => v ? new Date(v).toLocaleString("en-GB", { timeZone: "UTC", day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" }) + " UTC" : "Not established";

async function api(path: string, body?: unknown, method?: string) {
  const result = await fetch("/api/v1" + path, { method: method || (body === undefined ? "GET" : "POST"),
    headers: { "Content-Type": "application/json", "Idempotency-Key": crypto.randomUUID() },
    body: body === undefined ? undefined : JSON.stringify(body), cache: "no-store" });
  const value = await result.json();
  if (!result.ok) throw new Error(value.detail || "The request could not be completed");
  return value.data ?? value;
}

function Tag({ children, tone="neutral" }: { children: React.ReactNode; tone?: string }) {
  return <span className={"tag " + tone}>{children}</span>;
}

function Chart({ account }: { account: RecordValue | undefined }) {
  const container = useRef<HTMLDivElement>(null);
  useEffect(() => {
    let chart: ECharts | undefined;
    let stopped = false;
    const observer = new ResizeObserver(() => chart?.resize());
    if (container.current) observer.observe(container.current);
    async function draw() {
      const echarts = await import("echarts");
      if (stopped || !container.current) return;
      chart = echarts.init(container.current);
      let cash = Number(account?.initial_cash || 10000), shares = 0;
      const fills = [...(account?.fills || [])].sort((a,b) => a.at.localeCompare(b.at));
      const points: [string, number][] = fills.length ? [[new Date(new Date(fills[0].at).getTime()-1000).toISOString(), cash]] : [];
      for (const f of fills) {
        cash += (f.side === "buy" ? -1 : 1) * Number(f.quantity) * Number(f.price) - Number(f.fee);
        shares += (f.side === "buy" ? 1 : -1) * Number(f.quantity);
        points.push([f.at, cash + shares * Number(f.price)]);
      }
      chart.setOption({ animation: false, grid: { left: 16, right: 65, top: 25, bottom: 27 },
        tooltip: { trigger: "axis", backgroundColor: "#17202c", borderColor: "#344156", textStyle: { color: "#e4eaf3" }, valueFormatter: (v: unknown) => money(v) },
        xAxis: { type: "time", axisLine: { lineStyle: { color: "#26303e" } }, axisTick: { show: false }, splitLine: { show: false }, axisLabel: { color: "#7b899d", fontSize: 11 } },
        yAxis: { type: "value", position: "right", scale: true, splitNumber: 4, axisLabel: { color: "#7b899d", fontSize: 11, formatter: (v: number) => v.toLocaleString("en-US") }, splitLine: { lineStyle: { color: "#202a3860", type: "dashed" } } },
        series: [{ type: "line", data: points, symbol: "circle", symbolSize: 6, smooth: false,
          lineStyle: { width: 2, color: "#7ba2ff" }, itemStyle: { color: "#aac0ff" },
          areaStyle: { color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [{ offset: 0, color: "#4772ed30" }, { offset: 1, color: "#4772ed00" }]) } }] });
    }
    draw();
    return () => { stopped = true; observer.disconnect(); chart?.dispose(); };
  }, [account]);
  return <div className="chart-wrap"><div ref={container} className="chart" role="img" aria-label="Synthetic paper NAV computed from the recorded fill ledger"/>
    {!account?.fills?.length && <div className="chart-empty"><Activity size={22}/><b>Your execution history starts here</b><span>Run the synthetic round trip to inspect the full order lifecycle.</span></div>}</div>;
}

export default function Home() {
  const [view, setView] = useState<View>("Day trading");
  const [workspace, setWorkspace] = useState<RecordValue | null>(null);
  const [health, setHealth] = useState<RecordValue | null>(null);
  const [memory, setMemory] = useState<RecordValue[]>([]);
  const [audit, setAudit] = useState<RecordValue[]>([]);
  const [mode, setMode] = useState("current");
  const [asOf, setAsOf] = useState("2026-01-15T12:00");
  const [selectedAccount, setSelectedAccount] = useState("");
  const [evidence, setEvidence] = useState<RecordValue | null>(null);
  const [investigation, setInvestigation] = useState<RecordValue | null>(null);
  const [trial, setTrial] = useState<RecordValue | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState("");
  const [toast, setToast] = useState("");
  const [question, setQuestion] = useState("");
  const [filter, setFilter] = useState("");
  const [sourceStatus, setSourceStatus] = useState("all");
  const [sidebar, setSidebar] = useState(false);
  const [tourOpen,setTourOpen] = useState(false);
  const closeTour = useCallback(()=>setTourOpen(false),[]);
  const openGuide = () => {setSidebar(false);setTourOpen(true);};
  useEffect(()=>{if(isFirstVisit()) setTourOpen(true);},[]);
  const [mobile, setMobile] = useState(false);
  const [light, setLight] = useState(false);
  const closeNav = useCallback(() => setSidebar(false), []);
  const [importPreview, setImportPreview] = useState<RecordValue | null>(null);
  const fileInput = useRef<HTMLInputElement>(null);
  const [policy, setPolicy] = useState({ current: 0, forecast_bps: "32", uncertainty_bps: "10", cost_bps: "4", exit_cost_bps: "4", margin_bps: "0" });
  const [policyResult, setPolicyResult] = useState<RecordValue | null>(null);
  const temporal = { mode, as_of: mode === "current" ? null : new Date(asOf + ":00Z").toISOString() };
  const refresh = useCallback(async () => {
    try { const [w,h] = await Promise.all([api("/workspace"), api("/health")]); setWorkspace(w); setHealth(h); setError(""); }
    catch (e) { setHealth(null); setError((e as Error).message); }
  }, []);
  useEffect(() => { refresh(); const timer = setInterval(refresh, 5000); return () => clearInterval(timer); }, [refresh]);
  useEffect(() => {
    const query=window.matchMedia("(max-width:700px)");
    const update=()=>setMobile(query.matches); update(); query.addEventListener("change",update);
    try {setLight(localStorage.getItem("aegis-theme")==="light");} catch { /* Use the default theme when storage is disabled. */ }
    return()=>query.removeEventListener("change",update);
  },[]);
  useEffect(() => {
    if(!evidence&&!importPreview) return;
    const before=document.activeElement as HTMLElement | null;
    const drawer=document.querySelector('[role="dialog"]') as HTMLElement | null;
    const focusables=()=>drawer?.querySelectorAll<HTMLElement>('button:not([disabled]),a[href],input,textarea,select,summary,[tabindex="0"]') || [];
    const first=focusables()[0]; first?.focus();
    const key=(event:KeyboardEvent)=>{
      if(event.key==="Escape"){setEvidence(null);setImportPreview(null);}
      if(event.key==="Tab"){
        const items=focusables();if(!items.length)return;
        const start=items[0],end=items[items.length-1];
        if(event.shiftKey&&document.activeElement===start){event.preventDefault();end.focus();}
        else if(!event.shiftKey&&document.activeElement===end){event.preventDefault();start.focus();}
      }
    };
    document.addEventListener("keydown",key);
    return()=>{document.removeEventListener("keydown",key);before?.focus();};
  },[evidence,importPreview]);
  useEffect(() => { if (toast) { const id=setTimeout(()=>setToast(""),5000); return()=>clearTimeout(id); } },[toast]);
  useEffect(() => { if (view === "Memory" || view === "Overview") {
    const query = new URLSearchParams({ mode, all_versions: String(mode === "current") });
    if (mode !== "current") query.set("as_of", new Date(asOf + ":00Z").toISOString());
    api("/memory?"+query).then(setMemory).catch(e=>setError(e.message));
  } },[view,mode,asOf,workspace?.record_count]);
  useEffect(() => { if(view === "Audit trail") api("/audit").then(setAudit).catch(e=>setError(e.message)); },[view,workspace?.jobs?.length]);
  const accounts: RecordValue[] = workspace?.accounts || [];
  const account = accounts.find(a=>a.id===selectedAccount) || [...accounts].reverse().find(a=>a.fills.length) || accounts[0];
  const decisions: RecordValue[] = (workspace?.decisions || []).filter((d: RecordValue)=>!account || d.account_id===account.id);
  const activeJobs: RecordValue[] = (workspace?.jobs || []).filter((j: RecordValue)=>["queued","running","retry_wait"].includes(j.state));
  useEffect(() => {
    const followHash = () => {
      setView(viewFor(window.location.hash));
      window.scrollTo(0, 0);
      setFilter(""); setSidebar(false);
    };
    followHash();
    window.addEventListener("hashchange", followHash);
    return () => window.removeEventListener("hashchange", followHash);
  }, []);
  const navigate = (v: View) => {
    window.location.hash = routeFor(v);
    setView(v); setFilter(""); setSidebar(false);
  };
  async function action(name: string, fn: () => Promise<void>) {
    setBusy(name); setError("");
    try { await fn(); await refresh(); } catch(e) { setError((e as Error).message); } finally { setBusy(""); }
  }
  async function waitJob(id: string) {
    for(let i=0;i<150;i++) { const job=await api("/jobs/"+id); if(job.state==="succeeded") return job;
      if(["failed","cancelled"].includes(job.state)) throw new Error(job.error?.detail || "The job was cancelled");
      await new Promise(r=>setTimeout(r,800)); }
    throw new Error("This job is still running. Its durable status is available in the activity panel.");
  }
  function runReplay() { action("replay", async()=>{ const job=await api("/demos/round-trip",{}); const done=await waitJob(job.id); setSelectedAccount(done.result.account_id); setToast("Round trip reconciled · 2 orders · 3 distinct fills · $7.40 net result"); }); }
  function ask(text=question) { if(!text.trim()) return; action("investigate",async()=>{ const job=await api("/investigations",{question:text,temporal}); const done=await waitJob(job.id); setInvestigation(await api("/investigations/"+done.result_id)); setQuestion(""); navigate("Investigations"); }); }
  function runStudy() { action("study",async()=>{ const job=await api("/experiments",{name:"Earnings × reaction · synthetic method validation",fixture:true}); const done=await waitJob(job.id); setTrial(await api("/experiments/"+done.result_id)); }); }
  async function openEvidence(id: string) { try {setEvidence(await api("/evidence/"+id));}catch(e){setError((e as Error).message);} }
  const revenueVersions=memory.filter(r=>r.record_type==="financial_fact"&&r.metric==="revenue").sort((a,b)=>a.stored_at.localeCompare(b.stored_at));
  const originalRevenue=revenueVersions[0]; const revisedRevenue=revenueVersions.length>1?revenueVersions[revenueVersions.length-1]:null;
  const filteredMemory = memory.filter(r=>JSON.stringify([r.logical_key,r.title,r.metric,r.record_id]).toLowerCase().includes(filter.toLowerCase()));
  const sources: RecordValue[] = workspace?.sources || [];
  const visibleSources = sources.filter(s =>
    (sourceStatus === "all" || (sourceStatus === "ready") === (s.status === "ready")) &&
    [s.slug.replaceAll("_"," "), s.description, s.transport].join(" ").toLowerCase().includes(filter.trim().toLowerCase()));
  function exportJson(value: unknown, name: string) { const blob=new Blob([JSON.stringify(value,null,2)],{type:"application/json"}); const url=URL.createObjectURL(blob); const a=document.createElement("a"); a.href=url; a.download=name; a.click(); URL.revokeObjectURL(url); }

  return <div className={"terminal-shell"+(light?" light":"")}>
    <WorkspaceSidebar view={view} mobile={mobile} open={sidebar} close={closeNav} navigate={navigate} version={health?.version}
      guide={openGuide}/>
    {tourOpen && <WorkspaceTour key={view} view={view} onClose={closeTour}/>}
    <div className="main-shell" inert={mobile && sidebar ? true : undefined}><WorkspaceHeader view={view} navigate={navigate} openMenu={()=>setSidebar(true)}
      sidebar={sidebar} light={light} toggleTheme={()=>{setLight(!light);try {localStorage.setItem("aegis-theme",light?"dark":"light");} catch { /* Theme still applies for this visit. */ }}}
      ready={!!health} guide={openGuide} locked={tourOpen || !!evidence || !!importPreview || (mobile && sidebar)}/>
      <main>{view !== "Day trading" && <div className={"page-heading terminal-heading" + (["Company memory","Sources"].includes(view) ? " terrain-heading" : "")}>
        <div><h1>{view === "Overview" ? "Research overview" : view}</h1>
        {view==="Company memory" && <p>Desk policies, portfolio exposure and source history.</p>}
        {view==="Sources" && <p>Data connections, coverage and current permissions.</p>}</div>
        <div className="heading-actions">{view==="Company memory" ? <span className="tag blue">Local owner preview</span> :
          (view!=="Sources" && <button className="button secondary" onClick={()=>navigate("Sources")}><Radio size={14}/>Data sources</button>)}
          {["Overview","Portfolio","Trading desk"].includes(view) && <button className="button primary" disabled={!!busy} onClick={runReplay}><Play size={13}/>Run fixture replay</button>}
        </div></div>}
        {view!=="Sources"&&view!=="Company memory"&&view!=="Day trading"&&view!=="Charts"&&view!=="Strategy lab"&&view!=="Financial brain"&&<div className="context-strip"><div className="fixture-label"><FlaskConical size={14}/><b>{workspace?.sources?.some((s:RecordValue)=>s.status==="ready"&&s.slug!=="synthetic")?"Mixed-source workspace":"Synthetic workspace"}</b><span>Check each record's source and timing. Paper accounts remain fixtures.</span></div><button onClick={()=>navigate("Sources")}>Trading feed unconfigured<ChevronRight size={14}/></button></div>}
        {view==="Company memory"&&<CompanyMemory/>}
        {view==="Charts"&&<MarketCharts light={light}/>}
        {view==="Day trading"&&<DayTrading light={light}/>}
        {view==="Integrations"&&<Integrations/>}
        {view==="Strategy lab"&&<StrategyLab/>}
        {view==="Financial brain"&&<FinancialBrain/>}
        {view!=="Company memory"&&view!=="Charts"&&mode!=="current"&&<div className="history-banner"><History size={16}/><b>{mode==="market_as_of"?"Reconstructed market history":"AEGIS own-history replay"}</b><span>{time(temporal.as_of||undefined)}</span><button onClick={()=>setMode("current")}>Return to current</button></div>}
        {error&&<div className="error-banner" role="alert"><AlertTriangle size={17}/><span>{error}</span><button className="icon-button" aria-label="Dismiss error" onClick={()=>setError("")}><X size={16}/></button></div>}
        {!workspace&&!error&&<div className="loading"><Loader2 className="spin"/>Opening the local workspace…</div>}
        {workspace&&<>
          {(view==="Overview"||view==="Portfolio"||view==="Trading desk")&&<div className="metrics"><div className="metric"><span>Paper net asset value <Wallet size={14}/></span><strong>{money(account?.nav)}</strong><small><span className="good">{Number(account?.realized)>=0?"+":""}{money(account?.realized)}</span> realised · fixture account</small></div><div className="metric"><span>Available cash <Layers3 size={14}/></span><strong>{money(account?.available_cash)}</strong><small>{money(account?.reserved_cash)} reserved across working orders</small></div><div className="metric"><span>Decision trail <Activity size={14}/></span><strong>{decisions.length.toString().padStart(2,"0")}<em>decisions</em></strong><small>{account?.orders?.length||0} logical orders · {account?.fills?.length||0} distinct fills</small></div><div className="metric"><span>Evidence in memory <Database size={14}/></span><strong>{workspace.record_count.toString().padStart(2,"0")}<em>versions</em></strong><small><span className="subtle-dot"/>Immutable · publication & receipt tracked</small></div></div>}

          {view==="Overview"&&<><div className="overview-grid"><section className="panel nav-panel"><div className="panel-heading"><div><span className="overline">PORTFOLIO / USD</span><h2>Paper NAV <Tag tone="blue">REPLAY</Tag></h2></div><button className="text-button" onClick={()=>navigate("Portfolio")}>View portfolio <ChevronRight size={14}/></button></div><div className="chart-summary"><strong>{money(account?.nav)}</strong><span className="good">{Number(account?.realized)>=0?"+":""}{money(account?.realized)} <span className="muted">net realised</span></span><span className="chart-label">Recorded fill events · synthetic round trip</span></div><Chart account={account}/><div className="chart-footer"><span><i/>Ledger-derived NAV</span><span>USD · commissions included</span><button className="text-button" onClick={()=>navigate("Audit trail")}><ShieldCheck size={13}/>Inspect lineage</button></div></section><section className="panel analyst-panel"><div className="analyst-icon"><Search size={20}/></div><div className="overline">YOUR RESEARCH, CONNECTED</div><h2>Start with a question.<br/><span>End with evidence.</span></h2><p>Investigate a change with exact source versions, temporal context, and numbers you can verify.</p><form className="ask-box" onSubmit={e=>{e.preventDefault();ask();}}><textarea aria-label="Research question" value={question} onChange={e=>setQuestion(e.target.value)} placeholder="What changed in Aster’s revenue?"/><div><Tag>GROUNDED BASELINE</Tag><button className="ask-submit" aria-label="Investigate question" disabled={!!busy||!question.trim()}>{busy==="investigate"?<Loader2 size={16} className="spin"/>:<ArrowUpRight size={17}/>}</button></div></form><button className="suggestion" disabled={!!busy} onClick={()=>ask("Compare the original and revised Aster revenue disclosure.")}><FileText size={14}/>Compare the Aster revenue revision<ChevronRight size={13}/></button></section></div>
          <div className="lower-grid"><section className="panel"><div className="panel-heading"><h2>Decision journal <span className="count">{decisions.length}</span></h2><button className="text-button" onClick={()=>navigate("Trading desk")}>Open trading desk<ChevronRight size={14}/></button></div><div className="table-scroll"><table><thead><tr><th>INSTRUMENT</th><th>DECISION</th><th>FORECAST</th><th>NET LONG SCORE</th><th>POLICY</th></tr></thead><tbody>{decisions.length?decisions.slice(-4).reverse().map(d=><tr key={d.id} onClick={()=>setEvidence({title:`${d.action} · ${d.symbol}`,record_type:"decision",...d})} className="clickable"><td><div className="instrument"><span className="instrument-icon">A</span><div><b>{d.symbol}</b><small>Aster Example · synthetic</small></div></div></td><td><Tag tone={d.action==="BUY"?"green":d.action==="SELL"?"amber":"neutral"}>{d.action}</Tag></td><td className="mono">{d.forecast_bps} <small>bp</small></td><td className="mono">{number(d.score_long)} <small>bp</small></td><td><span className="mini-check"><Check size={12}/></span>net-edge-v1</td></tr>):<tr><td colSpan={5}><div className="empty-inline">No decisions yet. Run a replay to trace the first one.</div></td></tr>}</tbody></table></div></section><section className="panel evidence-pulse"><div className="panel-heading"><h2>Evidence pulse</h2><Database size={16}/></div>{originalRevenue&&revisedRevenue?<div className="revision-story"><span className="timeline-point"/><div><Tag tone="amber">REVISION</Tag><h3>Aster revenue restated</h3><p>A new version changes the current fact. The original remains in memory.</p><div className="revision-values"><span><small>ORIGINAL</small><b>{money(originalRevenue.value)}</b></span><ChevronRight size={18}/><span><small>REVISED</small><b>{money(revisedRevenue.value)}</b></span><Tag tone="amber">{number((Number(revisedRevenue.value)-Number(originalRevenue.value))/Number(originalRevenue.value)*100)}%</Tag></div><button className="text-button blue-text" onClick={()=>navigate("Memory")}>Inspect both versions<ChevronRight size={14}/></button></div></div>:<div className="empty-state"><Database/><h3>No eligible revisions</h3><p>No accessible revision is available in this evidence context.</p></div>}</section></div><div className="readiness-note"><Shield size={16}/><span>Research is experimental. Paper execution and live feed acceptance are tracked separately.</span><button className="text-button" onClick={()=>navigate("Sources")}>View readiness<ChevronRight size={14}/></button></div></>}

          {view==="Memory"&&<section className="panel"><div className="panel-heading wrap"><div><h2>Financial memory <Tag>{filteredMemory.length} VERSIONS</Tag></h2><p className="panel-subtitle">Eligibility is applied before retrieval and revision selection.</p></div><div className="toolbar"><select aria-label="Memory query mode" value={mode} onChange={e=>setMode(e.target.value)}><option value="current">Current · all versions</option><option value="market_as_of">Market as of</option><option value="system_as_of">System as of</option></select>{mode!=="current"&&<input aria-label="Historical UTC cutoff" type="datetime-local" value={asOf} onChange={e=>setAsOf(e.target.value)}/>}<button className="button secondary" onClick={()=>fileInput.current?.click()}><Plus size={14}/>Import JSON</button><input ref={fileInput} type="file" accept="application/json,.json" hidden onChange={e=>{const file=e.target.files?.[0];if(file)action("import",async()=>{if(file.size>8_000_000)throw new Error("Import exceeds 8 MB");const content=JSON.parse(await file.text());setImportPreview(await api("/imports",{records:content.records||content}));});e.target.value="";}}/></div></div><div className="filter-row"><Search size={15}/><input aria-label="Filter memory" placeholder="Search a metric, document, or record ID…" value={filter} onChange={e=>setFilter(e.target.value)}/><span>UTC timestamps</span></div><div className="table-scroll"><table><thead><tr><th>RECORD / LOGICAL KEY</th><th>VALUE</th><th>SOURCE AVAILABLE</th><th>AEGIS STORED</th><th>VERSION</th><th/></tr></thead><tbody>{filteredMemory.map(r=><tr className="clickable" key={r.record_id} tabIndex={0} aria-label={"Inspect "+(r.title||r.metric||r.logical_key)} onKeyDown={e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();openEvidence(r.record_id);}}} onClick={()=>openEvidence(r.record_id)}><td><div className="record-name"><FileText size={16}/><div><b>{r.title || (r.metric?r.metric.replaceAll("_"," "):r.record_type)}</b><small>{r.logical_key}</small></div></div></td><td className="mono">{r.value??"Document"} <small>{r.unit||""}</small></td><td>{time(r.source_available_at)}<small className="cell-detail">{r.availability_precision}</small></td><td>{time(r.stored_at)}</td><td><Tag tone={r.revision_of?"amber":"blue"}>{r.revision_of?"REVISION":"ORIGINAL"}</Tag></td><td><ChevronRight size={15}/></td></tr>)}</tbody></table>{!filteredMemory.length&&<div className="empty-state"><Database/><h3>No evidence was eligible at this time</h3><p>Try a later cutoff, a different query mode, or import permitted evidence.</p></div>}</div></section>}

          {view==="Investigations"&&<div className="investigation-layout"><section className="panel"><div className="panel-heading"><h2>Saved investigations</h2><Tag>{workspace.investigations.length}</Tag></div><form className="research-form" onSubmit={e=>{e.preventDefault();ask();}}><label htmlFor="investigation-question">A question worth answering</label><textarea id="investigation-question" value={question} onChange={e=>setQuestion(e.target.value)} placeholder="What revenue had Aster disclosed by 15 January?"/><button className="button primary" disabled={!!busy||!question.trim()}>{busy==="investigate"?<Loader2 size={15} className="spin"/>:<Search size={15}/>}Investigate</button></form><div className="saved-list">{[...workspace.investigations].reverse().map((r:RecordValue)=><button className={investigation?.id===r.id?"saved-item active":"saved-item"} key={r.id} onClick={()=>action("open",async()=>setInvestigation(await api("/investigations/"+r.id)))}><FileText size={16}/><span><b>{r.title}</b><small>{time(r.created_at)}</small></span><ChevronRight size={14}/></button>)}</div></section><section className="panel investigation-result">{investigation?<><div className="overline">FROZEN INVESTIGATION / V{investigation.version}</div><h2>{investigation.question}</h2><div className="result-meta"><Tag tone="blue">{investigation.temporal.mode.replaceAll("_"," ")}</Tag><span>Grounded baseline · {time(investigation.created_at)}</span></div>{investigation.revision_notice&&<div className="history-banner">{investigation.revision_notice}</div>}<p className="answer-intro">{investigation.answer}</p><div className="claims">{investigation.claims.map((c:RecordValue,i:number)=><article key={c.record_id}><div className="claim-index">{String(i+1).padStart(2,"0")}</div><div><Tag>{c.type==="calculation"?"VERIFIED CALCULATION":"GROUNDED FACT"}</Tag><h3>{c.text}</h3><p>{c.formula||"Read from the eligible stored record, with no inferred replacement value."}</p><div className="citations">{c.evidence_ids.map((id:string)=><button key={id} onClick={()=>openEvidence(id)}><FileText size={13}/>Source version {id.slice(0,8)}<ArrowUpRight size={13}/></button>)}</div></div></article>)}</div><div className="result-coverage"><ShieldCheck size={18}/><div><b>Coverage & limitations</b><p>{investigation.coverage}</p>{investigation.limitations.map((l:string)=><p key={l}>{l}</p>)}</div></div><button className="button secondary" disabled={!!busy} onClick={()=>ask(investigation.question)}><History size={14}/>Rerun with selected context</button></>:<div className="empty-state"><Search size={30}/><h3>Follow a question to its source</h3><p>Your saved answer keeps its exact evidence versions, cutoff, and calculation trail.</p><button className="text-button blue-text" onClick={()=>ask("Compare Aster original and revised revenue.")}>Investigate the Aster revision<ChevronRight size={14}/></button></div>}</section></div>}

          {view==="Trading desk"&&<><div className="two-col"><section className="panel"><div className="panel-heading"><h2>Decision laboratory</h2><Tag tone="blue">NET-EDGE-V1</Tag></div><div className="policy-form"><p>Evaluate an explicit forecast at the policy boundary. This calculation does not submit an order.</p><label>Current position<select value={policy.current} onChange={e=>setPolicy({...policy,current:Number(e.target.value)})}><option value={0}>Flat · no position</option><option value={1}>Long · existing sleeve</option></select></label><div className="form-grid">{[["forecast_bps","Expected return"],["uncertainty_bps","Uncertainty allowance"],["cost_bps","One-way cost"],["exit_cost_bps","Horizon exit cost"],["margin_bps","Switch margin"]].map(([key,label])=><label key={key}>{label} <small>bp</small><input type="number" step="0.25" value={policy[key as keyof typeof policy]} onChange={e=>setPolicy({...policy,[key]:e.target.value})}/></label>)}</div><button className="button primary" disabled={!!busy} onClick={()=>action("policy",async()=>setPolicyResult(await api("/policy/evaluate",policy)))}><Zap size={15}/>Evaluate policy</button>{policyResult&&<div className="policy-result"><Tag tone={policyResult.action==="BUY"?"green":"amber"}>{policyResult.action.replaceAll("_"," ")}</Tag><div><span>Flat score <b>{policyResult.score_flat} bp</b></span><span>Long score <b>{policyResult.score_long} bp</b></span></div><small>Ties retain the current state. A switch must strictly exceed the margin.</small></div>}</div></section><section className="panel"><div className="panel-heading"><h2>Execution readiness</h2><Shield size={17}/></div><div className="readiness-list">{[["Deterministic policy","Configured","good"],["Fill ledger & reservations","Local fixture path","good"],["Independent market feed","Not configured","warn"],["Paper broker account","Not exercised","warn"],["TradingView visibility","Unverified","muted"],["Live capital execution","Disabled by construction","muted"]].map(([a,b,c])=><div key={a}><span>{a}</span><b className={c}>{b}</b></div>)}</div><div className="method-card"><span className="overline">THE COMPLETE ROUND TRIP</span><h3>Buy. Restart. Reconcile. Sell.</h3><p>Two partial entry fills, one repeated notification, and a lost sell acknowledgment. The final cash must reconcile to $10,007.40.</p><button className="button secondary" disabled={!!busy} onClick={runReplay}><Play size={14}/>Run synthetic scenario</button></div></section></div><section className="panel top-gap"><div className="panel-heading"><h2>Decision trace</h2><span className="muted">Account-specific · exact decimal scores</span></div><div className="table-scroll"><table><thead><tr><th>INSTRUMENT</th><th>CUTOFF</th><th>FORECAST</th><th>ALLOWANCE</th><th>FLAT / LONG</th><th>ACTION</th><th>REASON</th></tr></thead><tbody>{decisions.map(d=><tr key={d.id}><td><b>{d.symbol}</b></td><td>{time(d.cutoff)}</td><td className="mono">{d.forecast_bps} bp</td><td className="mono">{d.uncertainty_bps} bp</td><td className="mono">{d.score_flat} / {d.score_long}</td><td><Tag tone={d.action==="BUY"?"green":"amber"}>{d.action}</Tag></td><td>{d.reasons.join(", ").replaceAll("_"," ").toLowerCase()}</td></tr>)}</tbody></table></div></section></>}

          {view==="Portfolio"&&<><div className="section-toolbar"><div className="toolbar"><Wallet size={16}/><select aria-label="Select paper account" value={account?.id||""} onChange={e=>setSelectedAccount(e.target.value)}>{accounts.map(a=><option key={a.id} value={a.id}>{a.name}</option>)}</select><Tag tone={account?.halted?"amber":"green"}>{account?.halted?"HALTED":"RECONCILED"}</Tag></div><button className={account?.halted?"button secondary":"button danger"} disabled={!!busy||!account} onClick={()=>action("halt",async()=>{await api(`/paper/portfolios/${account!.id}/halt`,{enabled:!account!.halted,reason:"Local owner changed the emergency control"});setToast(account!.halted?"New-risk halt released":"New exposure halted. Held positions are not automatically flattened.");})}><Square size={13}/>{account?.halted?"Release new-risk halt":"Halt new exposure"}</button></div><section className="panel"><div className="panel-heading"><h2>Positions</h2><span className="muted">Broker-emulated fixture ledger · USD</span></div><div className="table-scroll"><table><thead><tr><th>INSTRUMENT</th><th>HELD SHARES</th><th>AVG. ASSET COST</th><th>LAST FILL MARK</th><th>ASSET COST</th><th>EXPOSURE</th></tr></thead><tbody>{Object.entries(account?.positions||{}).map(([symbol,p]:[string,any])=><tr key={symbol}><td><b>{symbol}</b></td><td className="mono">{p.quantity}</td><td className="mono">{money(p.average_cost)}</td><td className="mono">{money(p.mark)}</td><td className="mono">{money(p.cost)}</td><td><Tag>{Number(p.quantity)?"LONG":"FLAT"}</Tag></td></tr>)}</tbody></table>{!Object.keys(account?.positions||{}).length&&<div className="empty-inline">No held positions. Cash is unallocated.</div>}</div></section><section className="panel top-gap"><div className="panel-heading"><h2>Orders & executions</h2><button className="text-button" onClick={()=>exportJson(account,"aegis-fixture-ledger.json")}><Download size={14}/>Export fixture ledger</button></div><div className="table-scroll"><table><thead><tr><th>SIDE / INSTRUMENT</th><th>CLIENT ORDER ID</th><th>FILLED / TARGET</th><th>LIMIT</th><th>STATE</th></tr></thead><tbody>{account?.orders.map((o:RecordValue)=><tr key={o.id}><td><Tag tone={o.side==="buy"?"green":"amber"}>{o.side.toUpperCase()}</Tag> <b>{o.symbol}</b></td><td className="mono small-mono">{o.client_order_id}</td><td className="mono">{o.filled_quantity} / {o.quantity}</td><td className="mono">{money(o.limit_price)}</td><td><Tag tone={o.status==="filled"?"green":"neutral"}>{o.status.replaceAll("_"," ")}</Tag></td></tr>)}</tbody></table></div><div className="ledger-caption">IMMUTABLE FILL POSTINGS <span>Click a fill to inspect its balanced journal.</span></div><div className="table-scroll"><table><thead><tr><th>FILL ID</th><th>EXECUTED</th><th>SIDE</th><th>QUANTITY</th><th>PRICE</th><th>ACTUAL FEE</th></tr></thead><tbody>{account?.fills.map((f:RecordValue)=><tr className="clickable" key={f.id} onClick={()=>setEvidence({title:`${f.side.toUpperCase()} ${f.quantity} ${f.symbol}`,record_type:"ledger",...f})}><td className="mono small-mono">{f.broker_fill_id}</td><td>{time(f.at)}</td><td>{f.side}</td><td className="mono">{f.quantity}</td><td className="mono">{money(f.price)}</td><td className="mono">{money(f.fee)}</td></tr>)}</tbody></table></div></section></>}

          {view==="Research"&&<><section className="research-hero panel"><div className="research-emblem"><FlaskConical size={27}/></div><div><div className="overline">RESEARCH PROGRAMME / EARNINGS × REACTION</div><h2>Does the reaction tell a different story?</h2><p>Compare seasonal earnings changes with the price response. Train, calibrate, and hold out chronologically, with purged label windows.</p><div className="research-tags"><Tag>5-SESSION HORIZON</Tag><Tag>RIDGE BASELINE</Tag><Tag tone="amber">EXPERIMENTAL</Tag></div></div><button className="button primary" disabled={!!busy} onClick={runStudy}>{busy==="study"?<Loader2 size={15} className="spin"/>:<Play size={14}/>}Run fixture study</button></section><div className="two-col top-gap"><section className="panel"><div className="panel-heading"><h2>Experiment register</h2><Tag>{workspace.experiments.length}</Tag></div>{workspace.experiments.length?workspace.experiments.map((e:RecordValue)=><button key={e.id} className="experiment-item" onClick={()=>action("trial",async()=>setTrial(await api("/experiments/"+e.id)))}><div><Tag tone="blue">SYNTHETIC</Tag><h3>{e.name}</h3><small>{time(e.created_at)} · {e.counts.test} held-out observations</small></div><ChevronRight size={16}/></button>):<div className="empty-state"><FlaskConical/><h3>Keep a record of every trial</h3><p>Start a synthetic study to validate the methodology. It cannot establish market performance.</p></div>}</section><section className="panel"><div className="panel-heading"><h2>Evaluation contract</h2><ShieldCheck size={17}/></div><div className="evaluation-items">{["Training-only scaling and regularisation","Mature labels at every boundary","Ten-day embargo between split windows","Price-only, earnings-only and amendment ablation","Five- and ten-date block uncertainty intervals","No automatic model or live-mode promotion"].map(t=><div key={t}><Check size={14}/>{t}</div>)}</div></section></div>{trial&&<section className="panel top-gap"><div className="panel-heading wrap"><div><h2>{trial.name}</h2><p className="panel-subtitle">Held-out forecast error · not a portfolio performance result</p></div><Tag tone="amber">NOT APPROVED FOR PROMOTION</Tag></div><div className="trial-summary"><span>Training <b>{trial.counts.training}</b></span><span>Calibration <b>{trial.counts.calibration}</b></span><span>Holdout <b>{trial.counts.test}</b></span><span>Excluded <b>{trial.counts.excluded}</b></span></div><div className="table-scroll"><table><thead><tr><th>CANDIDATE</th><th>TEST MAE</th><th>UNCERTAINTY ALLOWANCE</th><th>CALIBRATION COVERAGE</th></tr></thead><tbody>{trial.candidates.map((c:RecordValue)=><tr key={c.name}><td><b>{c.name.replaceAll("_"," ")}</b></td><td className="mono">{number(c.mae_bps)} bp</td><td className="mono">{number(c.uncertainty_bps)} bp</td><td className="mono">{number(c.calibration_coverage*100)}%</td></tr>)}</tbody></table></div><div className="result-coverage"><AlertTriangle size={18}/><div><b>Synthetic method validation only</b>{trial.limitations.map((l:string)=><p key={l}>{l}</p>)}</div></div></section>}</>}

          {view==="Sources"&&<><div className="sources-filter"><label><Search size={15}/><input aria-label="Search sources" value={filter} onChange={e=>setFilter(e.target.value)} placeholder="Search sources…"/></label>
            <select aria-label="Source status" value={sourceStatus} onChange={e=>setSourceStatus(e.target.value)}><option value="all">All statuses</option><option value="ready">Ready</option><option value="setup">Setup pending</option></select>
            <small>{visibleSources.length} of {sources.length} sources</small></div>{!visibleSources.length && <p className="context-strip">No matching sources.</p>}
            <div className="source-grid">{visibleSources.map((s:RecordValue)=><section className="panel source-card" key={s.id}><div className="source-card-top"><div className="source-icon">{s.transport==="stream"?<Radio size={20}/>:s.transport==="fixture"?<FlaskConical size={20}/>:<Database size={20}/>}</div><Tag tone={s.status==="ready"?"green":"neutral"}>{s.status==="ready"?(s.transport==="fixture"?"FIXTURE READY":"READY"):s.status.replaceAll("_"," ").toUpperCase()}</Tag></div><h2>{s.slug.replaceAll("_"," ")}</h2><p>{s.description}</p><div className="source-details"><span>Transport <b>{s.transport}</b></span><span>Coverage <b>{s.slug==="synthetic"?"Bundled examples":s.last_observation||s.period_end||"See source scope"}</b></span><span>Delay <b>{s.slug==="synthetic"?"Historical fixtures":s.last_observation?"Historical reference":"Unverified"}</b></span></div><div className="rights-row">{["storage","analysis","display","export"].map(r=><span key={r} className={s.permissions[r]?"permitted":""}>{s.permissions[r]?<Check size={11}/>:<Square size={9}/>} {r}</span>)}</div><button className="text-button" onClick={()=>setEvidence({title:s.description,record_type:"source configuration",...s,content_text:s.slug==="synthetic"?"Bundled records are explicitly synthetic and licensed for local verification.":s.status==="ready"?s.dataset_scope||s.description:`Required configuration: ${(s.secret_environment_variables||[]).join(", ")||"source manifest"}. Activation also requires dataset scope, allowed uses, retention, a connection preflight and observed freshness. Configure secrets locally; they never belong in a research question.`})}>Inspect requirements<ChevronRight size={14}/></button></section>)}</div><section className="panel top-gap"><div className="panel-heading"><h2>External demonstration checklist</h2><Tag tone="amber">NOT OBSERVED</Tag></div><div className="acceptance-grid">{[["01","Entitled streaming inputs","Issuer and proxy quotes during a regular open session, with feed identity and per-symbol freshness."],["02","Broker-paper lifecycle","Actual paper buy, partial/final fills, restart reconciliation, and cash/position agreement."],["03","TradingView visibility","The same supported broker account, with API-originated order and fill visibility recorded."]].map(([n,t,d])=><article key={n}><span className="mono">{n}</span><h3>{t}</h3><p>{d}</p><Tag>EXTERNAL DEPENDENCY</Tag></article>)}</div></section></>}

          {view==="Audit trail"&&<section className="panel"><div className="panel-heading"><h2>Append-only event journal</h2><Tag tone="blue">HASH LINKED</Tag></div><div className="table-scroll"><table><thead><tr><th>SEQUENCE</th><th>EVENT</th><th>RECORDED</th><th>PAYLOAD HASH</th><th/></tr></thead><tbody>{[...audit].reverse().map(e=><tr className="clickable" key={e.event_id} onClick={()=>setEvidence({title:e.event_type,record_type:"audit event",...e})}><td className="mono muted">{String(e.sequence).padStart(4,"0")}</td><td><b>{e.event_type.replace(/([a-z])([A-Z])/g,"$1 $2")}</b></td><td>{time(e.at)}</td><td className="mono small-mono">{e.payload_hash.slice(0,24)}…</td><td><ChevronRight size={14}/></td></tr>)}</tbody></table></div><div className="table-note">Hash linking supports integrity checks. Local database administrators remain able to modify the database.</div></section>}

          {activeJobs.length>0&&<section className="job-bar" aria-live="polite"><Loader2 size={15} className="spin"/><div><b>{activeJobs[0].kind.replaceAll("_"," ")}</b><span>{activeJobs[0].progress}% · checkpoint {activeJobs[0].checkpoint} · saved to database</span></div><button className="text-button" onClick={()=>action("cancel",async()=>{await api(`/jobs/${activeJobs[0].id}/cancel`,{});})}>Cancel job</button></section>}
        </>}
        <footer className="page-footer"><span><Shield size={12}/>AEGIS Terminal · v4.2</span><span>Local workspace · USD accounting · All times UTC</span></footer>
      </main>
    </div>
    {toast&&<div className="toast" role="status"><Check size={16}/>{toast}</div>}
    {evidence&&<div className="drawer-backdrop" onClick={()=>setEvidence(null)}><aside className="evidence-drawer" role="dialog" aria-modal="true" aria-label="Evidence details" onClick={e=>e.stopPropagation()}><div className="drawer-heading"><span><FileText size={16}/>EVIDENCE INSPECTOR</span><button className="icon-button" aria-label="Close evidence" onClick={()=>setEvidence(null)}><X size={19}/></button></div><Tag tone="blue">{String(evidence.record_type||"RECORD").replaceAll("_"," ")}</Tag><h2>{evidence.title||evidence.metric||evidence.logical_key}</h2><div className="source-label"><FlaskConical size={14}/>Synthetic or locally recorded evidence</div>{evidence.record_id&&<div className="evidence-meta"><span>VERSION ID<b className="mono">{evidence.record_id}</b></span><span>PUBLICLY AVAILABLE<b>{time(evidence.source_available_at)}</b></span><span>AEGIS RECEIVED<b>{time(evidence.received_at)}</b></span><span>AVAILABILITY PRECISION<b>{evidence.availability_precision}</b></span></div>}{evidence.content_text&&<div className="source-excerpt"><span className="overline">EXACT STORED CONTENT / UNTRUSTED SOURCE</span><p>{evidence.content_text}</p></div>}{evidence.value&&<div className="evidence-number"><small>STORED VALUE</small><b>{evidence.value} <span>{evidence.unit}</span></b></div>}{evidence.revision_of&&<button className="button secondary" onClick={()=>openEvidence(evidence.revision_of)}><History size={14}/>Open the preceding version</button>}{evidence.evidence_ids?.length>0&&<div className="citations">{evidence.evidence_ids.map((id:string)=><button key={id} onClick={()=>openEvidence(id)}><Link2 size={13}/>Open source {id.slice(0,8)}</button>)}</div>}{evidence.postings&&<div className="table-scroll"><table><thead><tr><th>ACCOUNT</th><th>POSTING / USD</th></tr></thead><tbody>{evidence.postings.map((p:RecordValue)=><tr key={p.account}><td>{p.account}</td><td className="mono">{number(p.amount,6)}</td></tr>)}</tbody></table><div className="table-note">Journal balance: {number(evidence.postings.reduce((n:number,p:RecordValue)=>n+Number(p.amount),0),8)} USD</div></div>}<details className="raw-record"><summary>Inspect the full versioned record</summary><pre>{JSON.stringify(evidence,null,2)}</pre></details></aside></div>}
    {importPreview&&<div className="modal-backdrop"><section className="panel import-modal" role="dialog" aria-modal="true" aria-label="Import preview"><div className="panel-heading"><h2>Validate before publishing</h2><button className="icon-button" aria-label="Close import" onClick={()=>setImportPreview(null)}><X size={18}/></button></div><p>{importPreview.count-importPreview.quarantine.length} valid records. {importPreview.quarantine.length} quarantined rows.</p>{importPreview.quarantine.map((q:RecordValue)=><div className="quarantine" key={q.row}><b>Row {q.row+1} · {q.reason}</b><p>{q.detail}</p></div>)}<p className="muted">Canonical versions will be immutable. Invalid rows remain listed in quarantine.</p><button className="button primary" disabled={!!busy} onClick={()=>action("commit",async()=>{await api(`/imports/${importPreview.id}/commit`,{preview_hash:importPreview.preview_hash,accept_quarantine:importPreview.quarantine.length>0});setImportPreview(null);setToast("Valid evidence published. Original versions preserved.");await refresh();})}>{importPreview.quarantine.length?"Acknowledge quarantine & publish valid rows":"Commit validated import"}</button></section></div>}
  </div>;
}
