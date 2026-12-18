"use client";
import { useCallback, useEffect, useState } from "react";
import { Activity, ArrowUpRight, ChevronDown, Radar, ShieldCheck, Target, Wallet, ScanLine } from "lucide-react";
import { MarketMonitor } from "./market-monitor";
import { SignalWeave } from "./signal-weave";
import "./paper-trading.css";
type Value=Record<string,any>;
async function api(path:string,body?:unknown){const r=await fetch("/api/v1"+path,{method:body===undefined?"GET":"POST",cache:"no-store",headers:{"Content-Type":"application/json","Idempotency-Key":crypto.randomUUID()},body:body===undefined?undefined:JSON.stringify(body)});const v=await r.json();if(!r.ok)throw new Error(v.detail||"Request failed");return v.data;}
const usd=(v:unknown)=>new Intl.NumberFormat("en-US",{style:"currency",currency:"USD"}).format(Number(v||0));
export function DayTrading({light}: {light:boolean}){
  const [state,setState]=useState<Value|null>(null),[error,setError]=useState(""),[busy,setBusy]=useState("");
  const [attest,setAttest]=useState<Record<string,string>>({});
  const [explained,setExplained]=useState<string|null>(null);
  const load=useCallback(async()=>setState(await api("/day-trading")),[]);
  const [readError,setReadError]=useState("");
  const refresh=useCallback(()=>load().then(()=>setReadError(""),e=>setReadError(e.message)),[load]);
  useEffect(()=>{void refresh();const timer=setInterval(refresh,15000);return()=>clearInterval(timer);},[refresh]);
  async function action(path:string,body:unknown={}){setBusy("Updating the evidence and mandate…");setError("");try{await api(path,body);await load();}catch(e){setError(e instanceof Error?e.message:"Update failed");}finally{setBusy("");}}
  async function rights(provider:Value){setBusy("Recording the permitted account-data scope…");setError("");try{const sources=await api("/sources");const source=sources.find((s:Value)=>s.id===provider.source_id);await api("/sources/"+source.id+"/configure",{expected_version:source.version,permissions:{storage:true,analysis:true,display:true,model_processing:true,export:false,redistribution:false},rights_attestation:attest[provider.id],dataset_scope:"Owner-authorised local account research only; no customer redistribution or commercial licence inferred"});await load();}catch(e){setError(e instanceof Error?e.message:"Configuration failed");}finally{setBusy("");}}
  if(!state)return <section className="desk-hero"><SignalWeave/><div className="desk-hero-content">
    <div className="hero-mode"><Wallet size={13}/>Paper trading</div><h1>Day trading</h1>
    <p role="status">{readError?"The paper account is unavailable.":"Loading the paper account…"}</p>
    {readError&&<div className="hero-actions"><button className="button hero-secondary" onClick={refresh}>Try again</button></div>}
  </div></section>;
  const trial=state.trial,policy=state.policy,scan=state.scan;
  const equity=trial ? Number(trial.equity) : null;
  const pnl=equity===null ? null : equity-Number(trial.initial_usd);
  const gainTarget=Number(policy.initial_usd)*Number(policy.profit_target_percent)/100;
  const status=!trial?"Paper fund not opened":trial.execution_mode==="intraday"?String(trial.status || "Intraday trial").replaceAll("_"," "):"Daily reference trial";
  const metrics=[
    {label:"Paper balance",value:equity===null?"—":usd(equity),icon:Wallet,note:"Simulated account",detail:trial?"The trial opened with "+usd(trial.initial_usd)+". This figure shows its latest recorded equity in US dollars.":"The paper account has not been opened yet."},
    {label:"Gain or loss",value:pnl===null?"—":(pnl>0?"+":"")+usd(pnl),icon:Activity,note:"Since the trial began",tone:pnl===null||pnl===0?"":pnl>0?"positive":"negative",detail:"The difference between your current paper balance and the amount the trial started with."},
    {label:"Loss trigger",value:usd(policy.max_loss_usd),icon:ShieldCheck,note:"Exit at "+usd(policy.loss_floor_usd),detail:"The strategy aims to exit at "+usd(policy.loss_floor_usd)+" of equity. Cash set aside: "+usd(policy.cash_lock_usd)+". Price gaps and costs can take the balance below the trigger."},
    {label:"Profit goal",value:">"+usd(gainTarget),icon:Target,note:"Above "+policy.profit_target_percent+"% return",detail:"To meet the goal, the trial must finish above "+usd(Number(policy.initial_usd)+gainTarget)+" in total equity. This is a target for evaluating the strategy."}
  ];
  return <div className="trading-terminal">
    <section className="desk-hero">
      <SignalWeave/>
      <div className="desk-hero-content"><div className="hero-mode"><Wallet size={13}/>Paper trading</div>
        <h1>Day trading</h1><p className="feed-state"><i/>{status.charAt(0).toUpperCase()+status.slice(1)}</p>
        <div className="hero-actions"><a className="button primary" data-tour="forecasts" href="#charts">Forecasts &amp; signals<ArrowUpRight size={16}/></a>
        <button className="button hero-secondary" disabled={!!busy} onClick={()=>action("/day-trading/scan")}><ScanLine size={15}/>Run market scan</button></div>
      </div>
    </section>
    {(error||readError)&&<div className="error-banner" role="alert">{error||"Account refresh failed. Showing the last loaded figures."}</div>}{busy&&<div className="context-strip" role="status">{busy}</div>}
    <section className="account-metrics" aria-label="Paper account summary" data-tour="balance">
      <div className="account-cards">{metrics.map(({label,value,icon:Icon,note,tone})=><button key={label}
        type="button" aria-expanded={explained===label} aria-controls="metric-explanation" onClick={()=>setExplained(explained===label?null:label)}>
        <span className="metric-title"><Icon size={16}/>{label}<ChevronDown size={13}/></span>
        <strong className={tone}>{value}</strong><small>{note}</small>
      </button>)}</div>
      <div className="metric-explanation" id="metric-explanation" hidden={!explained}>
        <b>{explained}</b><span>{metrics.find(m=>m.label===explained)?.detail}</span>
      </div>
    </section>
    <MarketMonitor light={light}/>
    {trial?.execution_mode!=="intraday"&&<section className="panel trial-launch"><div><h3>Replace the daily reference-rate test</h3><p>Keep the same fund and dates, archive the old mandate, remove the cash lock and disable ECB reference-rate conversions.</p></div><button className="button primary" disabled={!!busy} onClick={()=>action("/day-trading/revise")}>Apply intraday mandate</button></section>}
    <div className="terminal-lower"><section className="panel scanner-panel"><div className="desk-panel-head"><h2><Radar size={17}/>Market scanner</h2><span className="scan-state">{scan.selection}</span></div>
      <div className="scanner-body"><p><b>{scan.price_series_screened}</b> price series screened <span> / </span><b>{scan.live_candidates}</b> eligible live entries</p>
      <small>{scan.reason}. {state.last_saved_scan_at && "Last saved scan "+new Date(state.last_saved_scan_at).toISOString().replace("T"," ").slice(0,19)+" UTC."}</small>
      <div className="table-scroll"><table><thead><tr><th>ASSET CLASS</th><th>DATA AVAILABILITY</th></tr></thead><tbody>{scan.coverage.map((c:Value)=><tr key={c.asset_class}><td>{c.asset_class}</td><td>{c.status.replaceAll("_"," ")}</td></tr>)}</tbody></table></div>
      {!!scan.rows.length&&<details><summary>Inspect price-series exclusions and research ranking</summary><div className="table-scroll"><table><thead><tr><th>INSTRUMENT</th><th>RESEARCH MOMENTUM</th><th>WHY NO LIVE ENTRY</th></tr></thead><tbody>{scan.rows.map((r:Value)=><tr key={r.dataset_id}><td>{r.symbol}</td><td>{r.momentum_bps===null?"—":Number(r.momentum_bps).toFixed(2)+" bp"}</td><td>{r.reasons.join("; ")}</td></tr>)}</tbody></table></div></details>}
      </div></section>
      <section className="panel risk-panel"><div className="desk-panel-head"><h2><ShieldCheck size={17}/>Risk controls</h2></div>
        <dl>{[["Cash locked",usd(policy.cash_lock_usd)],["Planned loss per trade",usd(policy.risk_per_trade_usd)],["Daily loss trigger",usd(policy.max_daily_loss_usd)],["Flatten before close",policy.flatten_before_close_minutes+" min"]].map(([label,value])=><div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}</dl>
        <p>Long-only paper mandate. Gaps and costs can exceed a loss trigger.</p>
        <details><summary>View mandate</summary><pre>{JSON.stringify(policy,null,2)}</pre></details>
      </section></div>
    <details className="panel terminal-provider"><summary><span>Broker data setup</span><small>Angel One / Trading 212</small></summary>
    <section className="panel strategy-findings"><h2>Set up Angel One SmartAPI</h2><ol><li>Open <a href="https://smartapi.angelone.in/" target="_blank" rel="noopener noreferrer">SmartAPI ↗</a> and register/sign in using your Angel One account.</li><li>Create the API application required by the current SmartAPI portal. Enable its required authentication/TOTP and any applicable IP settings. Complete account confirmations yourself.</li><li>Use the official login flow to obtain your API key and current session JWT. AEGIS does not need your account PIN, TOTP seed or permission to place orders.</li><li>Put the values in AEGIS’s local ignored <code>.env</code> using the field names below, then restart AEGIS. Never paste them into this chat.</li><li>Confirm the provider’s permitted data-use scope below. Your account access alone does not establish commercial multi-user redistribution rights.</li></ol><p>SmartAPI sessions expire; renew the session through the provider flow when required. Indian prices are normally in INR: USD fund sizing also needs a suitable FX valuation input. Historical candles alone do not establish a verified live feed.</p></section>
    <div className="integration-grid">{state.providers.map((p:Value)=><section className="panel strategy-findings" key={p.id}><h3>{p.name}</h3><span className="tag amber">{p.missing_configuration.length?"LOCAL SETUP REQUIRED":"SECRETS PRESENT · UNVERIFIED"}</span><p>{p.capability}. Rights: {p.rights_configured?"local use scope recorded":"not recorded"}.</p><p>Required local fields:</p><ul>{(p.id==="angelone"?["AEGIS_ANGEL_API_KEY","AEGIS_ANGEL_JWT","AEGIS_ANGEL_LOCAL_IP","AEGIS_ANGEL_PUBLIC_IP","AEGIS_ANGEL_MAC"]:["AEGIS_T212_ENV (demo or live)","AEGIS_T212_API_KEY","AEGIS_T212_API_SECRET"]).map(k=><li key={k}><code>{k}</code></li>)}</ul>{p.id==="trading212"&&<p>In Trading 212, create an API key with <b>metadata/read scope only</b>, select demo or live explicitly, and save its key/secret locally. This adapter retrieves the instrument catalogue; it does not provide a verified price stream. <a href="https://docs.trading212.com/" target="_blank" rel="noopener noreferrer">Official API documentation ↗</a></p>}
      <label>Permitted local data use<textarea aria-label={p.name+" data-use attestation"} rows={3} value={attest[p.id]||""} placeholder="Describe the provider permission covering storage and local numerical analysis. No credentials." onChange={e=>setAttest({...attest,[p.id]:e.target.value})}/></label><p>Recording this grants local storage, analysis, display and numerical processing in AEGIS; export and redistribution remain disabled.</p><button className="button secondary" disabled={!!busy||(attest[p.id]||"").length<15} onClick={()=>rights(p)}>Record local data-use scope</button>
      {p.id==="trading212"&&<button className="button primary" disabled={!!busy||!p.rights_configured||!!p.missing_configuration.length} onClick={()=>action("/broker-data/trading212/instruments")}>Fetch instrument catalogue</button>}
      {p.last_capture&&<p>Last {p.last_capture.operation} capture: {p.last_capture.items} items · {p.last_capture.received_at}. Live feed verified: no.</p>}</section>)}</div>
    </details>
  </div>;
}
