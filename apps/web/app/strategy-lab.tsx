"use client";
import { useCallback, useEffect, useRef, useState } from "react";

type Value = Record<string, any>;
async function api(path: string, body?: unknown) {
  const response = await fetch("/api/v1"+path,{method:body===undefined?"GET":"POST",cache:"no-store",
    headers:{"Content-Type":"application/json","Idempotency-Key":crypto.randomUUID()},body:body===undefined?undefined:JSON.stringify(body)});
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || "Research request failed");
  return data.data;
}
const pct = (value: unknown) => value === undefined || value === null ? "Not tested" : Number(value).toLocaleString("en-GB",{maximumFractionDigits:3})+"%";
// First-party construction templates. Unreviewed model prose never defines option legs.
const optionConstruction: Record<string,string> = {
  bull_call_debit_spread:"Buy the lower-strike call and sell the higher-strike call, with the same underlying, expiry and equal contract quantities. Verify multiplier and settlement compatibility. No strikes or premiums are selected here.",
  bear_put_debit_spread:"Buy the higher-strike put and sell the lower-strike put, with the same underlying, expiry and equal contract quantities. Verify multiplier and settlement compatibility. No strikes or premiums are selected here.",
  no_options_proposal:"No options structure is proposed. Remain flat until an independently evaluated design and eligible contract data exist.",
};

function Performance({ evaluation }: { evaluation:Value }) {
  const series = [evaluation.holdout?.curve || [],evaluation.buy_hold_baseline?.curve || []];
  const values = series.flat().map((p:Value)=>Number(p.nav));
  if (!values.length) return null;
  const low = Math.min(10000,...values)-5, high = Math.max(10000,...values)+5;
  const path = (points:Value[]) => points.map((p,i)=>`${i?"L":"M"}${38+i/Math.max(1,points.length-1)*720},${185-(Number(p.nav)-low)/(high-low)*155}`).join(" ");
  return <div className="strategy-performance"><svg viewBox="0 0 800 215" role="img" aria-label="Historical holdout NAV: selected rule in blue and buy-and-hold reference in grey; simulated ten-percent cash sleeve">
    {[0,.5,1].map(t=><g key={t}><line x1="38" x2="758" y1={185-t*155} y2={185-t*155} stroke="currentColor" opacity=".12"/><text x="40" y={180-t*155} fill="currentColor" fontSize="10">{(low+t*(high-low)).toFixed(0)}</text></g>)}
    <path d={path(series[1])} fill="none" stroke="#8b96a9" strokeWidth="2" strokeDasharray="5 4"/>
    <path d={path(series[0])} fill="none" stroke="#7b9aff" strokeWidth="2.5"/>
    <text x="38" y="207" fill="currentColor" fontSize="10">{evaluation.windows.holdout_start.slice(0,10)}</text><text x="680" y="207" fill="currentColor" fontSize="10">{evaluation.windows.holdout_end.slice(0,10)}</text></svg>
    <p>Blue: selected rule · Grey: same-sleeve buy/hold · Hypothetical NAV on 10,000 cash units. Terminal exit costs are reserved in reported returns.</p></div>;
}

export function StrategyLab() {
  const [objective,setObjective] = useState("Investigate trend persistence versus mean reversion. Design falsifiable buy/sell/hold rules, test costs and downside, and assess whether an options structure deserves further research.");
  const [dataset,setDataset] = useState("");
  const [datasets,setDatasets] = useState<Value[]>([]);
  const [reports,setReports] = useState<Value[]>([]);
  const [selected,setSelected] = useState("");
  const [cost,setCost] = useState("10");
  const [busy,setBusy] = useState("");
  const [error,setError] = useState("");
  const upload = useRef<HTMLInputElement>(null);
  const refresh = useCallback(async()=>{const [d,r]=await Promise.all([api("/strategy/datasets"),api("/strategy/research")]);setDatasets(d);setReports(r);},[]);
  useEffect(()=>{refresh().catch(e=>setError(e.message));},[refresh]);
  async function research() {
    setBusy("Local AI is designing constrained candidate rules from the training window…");setError("");
    try {
      const job = await api("/strategy/research",{objective,dataset_id:dataset||null,one_way_cost_bps:cost});
      for(let attempt=0;attempt<310;attempt++) {
        const state=await api("/jobs/"+job.id);
        if(state.state==="failed") throw new Error(state.error?.detail||"Research failed; inspect the saved job in the audit trail.");
        if(state.state==="cancelled") throw new Error("Research job was cancelled.");
        if(state.state==="succeeded"){await refresh();setSelected(state.result_id);return;}
        await new Promise(resolve=>setTimeout(resolve,1000));
      }
      throw new Error("Research is still running. Refresh saved runs before retrying.");
    } catch(e){setError(e instanceof Error?e.message:"Research failed");}
    finally{setBusy("");}
  }
  const ordered=[...reports].sort((a,b)=>b.created_at.localeCompare(a.created_at));
  const report=reports.find(r=>r.id===selected)||ordered[0];
  const evaluation=report?.evaluation;
  return <div className="strategy-workspace">
    <section className="panel strategy-command"><span className="overline">RESEARCH → DESIGN → TEST → EXPLAIN</span><h2>Give the AI a research mandate.</h2>
      <p>Local Ollama proposes interpretable trend and mean-reversion rules with a thesis and failure conditions. AEGIS validates the design, selects using a later validation window, then evaluates the selected rule on a held-out window.</p>
      <label>Research objective<textarea value={objective} maxLength={2000} onChange={e=>setObjective(e.target.value)} rows={4}/></label>
      <div className="market-controls"><label>Evidence dataset<select value={dataset} onChange={e=>setDataset(e.target.value)}><option value="">Synthetic price tape · 420 observations</option>{datasets.map(d=><option key={d.id} value={d.id}>{d.symbol} · {d.bar_count} observations · imported reconstruction</option>)}</select></label>
        <label>One-way fees + spread + slippage (bp)<input type="number" min="0.01" max="100" step="0.5" value={cost} onChange={e=>setCost(e.target.value)}/></label></div>
      <div className="strategy-actions"><button className="button primary" disabled={!!busy||objective.trim().length<10} onClick={research}>{busy?"Research running…":"Design and test strategy"}</button>
        <button className="button secondary" disabled={!!busy} onClick={()=>upload.current?.click()}>Import entitled price dataset</button>
        <button className="text-button" onClick={()=>refresh().catch(e=>setError(e.message))}>Refresh saved runs</button></div>
      <input ref={upload} type="file" accept="application/json,.json" hidden onChange={async e=>{const file=e.target.files?.[0];e.target.value="";if(!file)return;setBusy("Validating dataset permissions and chronology…");setError("");try{if(file.size>6_000_000)throw new Error("Dataset exceeds 6 MB");const saved=await api("/strategy/datasets",JSON.parse(await file.text()));await refresh();setDataset(saved.id);}catch(e){setError(e instanceof Error?e.message:"Import failed");}finally{setBusy("");}}}/>
      <p className="market-note">{dataset?"Imported historical reconstruction; source analysis, storage and local-model permissions are required.":"Synthetic input. This run tests research mechanics and cannot establish a market edge."} The initial evaluator models cash equities/spot only. Options proposals are unpriced hypotheses.</p>
    </section>
    {busy&&<div className="context-strip" role="status">{busy}</div>}{error&&<div className="error-banner" role="alert">{error}</div>}
    {report&&evaluation&&<>
      <div className="section-toolbar"><label>Saved research run <select aria-label="Saved strategy research" value={report.id} onChange={e=>setSelected(e.target.value)}>{ordered.map(r=><option key={r.id} value={r.id}>{r.symbol} · {new Date(r.created_at).toLocaleString("en-GB",{timeZone:"UTC"})} UTC</option>)}</select></label><span className="tag amber">{report.data_mode.replaceAll("_"," ").toUpperCase()}</span></div>
      <section className="panel strategy-verdict"><div><span className="overline">RESEARCH VERDICT</span><h2>{evaluation.verdict==="rejected"?"This design did not pass the research gates.":"A candidate for further testing."}</h2><span className="tag amber">AI INTERPRETATION · UNREVIEWED</span><p>{report.design.research_summary}</p></div><span className="tag amber">NOT PROMOTED</span></section>
      <div className="strategy-signal-grid"><section className="panel"><span className="overline">HISTORICAL RESEARCH SIGNAL</span><h2>{evaluation.signal.action}</h2><p>As of {evaluation.signal.as_of}. {evaluation.signal.raw_rule_action&&"Raw rule action: "+evaluation.signal.raw_rule_action+"."} These are archived research outputs.</p></section>
        <section className="panel"><span className="overline">LIVE SIGNAL</span><h2>ABSTAIN</h2><p>{evaluation.signal.reason}</p></section>
        <section className="panel"><span className="overline">OPTIONS STRUCTURE · FIXED TEMPLATE</span><h2>{report.design.options_structure.replaceAll("_"," ")}</h2><p>{optionConstruction[report.design.options_structure] || "Unsupported options structure. No trade is permitted."}</p><span className="tag amber">UNPRICED · ABSTAIN</span></section></div>
      {!!evaluation.rejection_reasons.length&&<section className="panel strategy-findings"><h3>Why the design was rejected</h3><ul>{evaluation.rejection_reasons.map((r:string)=><li key={r}>{r}</li>)}</ul></section>}
      <section className="panel"><div className="panel-heading"><h2>Chronological evaluation</h2><span className="tag">{evaluation.counts.training} TRAIN / {evaluation.counts.validation} VALIDATE / {evaluation.counts.holdout} HOLDOUT</span></div>
        <div className="table-scroll"><table><thead><tr><th>CANDIDATE / RULE</th><th>VALIDATION RETURN</th><th>DRAWDOWN</th><th>CLOSED TRADES</th><th>VALIDATION GATE</th></tr></thead><tbody>{evaluation.candidates.map((c:Value,i:number)=><tr key={i}><td><b>{c.rule.name}</b><small className="cell-detail">{c.rule.family.replaceAll("_"," ")} · {c.rule.fast}/{c.rule.slow} bars · {c.rule.threshold_bps} bp</small></td><td>{pct(c.metrics.net_return_percent)}</td><td>{pct(c.metrics.max_drawdown_percent)}</td><td>{c.metrics.closed_trades}</td><td>{c.rejection_reasons.join("; ")||"Eligible for selection"}</td></tr>)}</tbody></table></div>
        <div className="strategy-holdout"><div><span>Selected rule · holdout net return</span><strong>{pct(evaluation.holdout?.net_return_percent)}</strong></div><div><span>Same-sleeve buy/hold</span><strong>{pct(evaluation.buy_hold_baseline.net_return_percent)}</strong></div><div><span>Selected rule · double costs</span><strong>{pct(evaluation.double_cost_holdout?.net_return_percent)}</strong></div></div><Performance evaluation={evaluation}/>
      </section>
      <div className="two-col"><section className="panel strategy-findings"><h3>AI hypotheses · unreviewed</h3>{evaluation.candidates.map((c:Value,i:number)=><div key={i}><h4>{c.rule.name}</h4><p><b>Evaluated rule:</b> {c.rule.family==="trend"?`Buy above +${c.rule.threshold_bps} bp fast/slow average divergence; exit below -${c.rule.threshold_bps} bp.`:`Buy below -${c.rule.threshold_bps} bp fast/slow average divergence; exit at zero.`} Windows: {c.rule.fast}/{c.rule.slow} bars. Otherwise retain the existing position.</p><p>{c.rule.thesis}</p><p><b>Proposed falsification (not an automated test):</b> {c.rule.falsification}</p></div>)}</section>
        <section className="panel strategy-findings"><h3>Options requirements</h3><p>Both directional signals and options contracts are in scope. A spot backtest cannot validate an options strategy.</p><ul>{evaluation.options.missing.map((v:string)=><li key={v}>{v}</li>)}</ul><a href="https://www.optionseducation.org/strategies/all-strategies" target="_blank" rel="noopener noreferrer">Options Industry Council strategy reference ↗</a></section></div>
      <section className="panel strategy-findings"><h3>Assumptions, evidence and limitations</h3><ul>{[...evaluation.assumptions,...evaluation.limitations].map((v:string)=><li key={v}>{v}</li>)}</ul><details><summary>Inspect the frozen research record</summary><pre>{JSON.stringify({training_evidence:report.training_packet,model:report.model,design_hash:report.design_hash,data_hash:report.data_hash,costs:report.costs,windows:evaluation.windows,selection:evaluation.selection},null,2)}</pre></details></section>
    </>}
    <section className="panel strategy-findings"><h3>Public crypto data: permission checks remain active</h3><p>Public access is not a grant for commercial AI processing. Coinbase’s current terms restrict AI-related use without consent, and Binance Vision’s dataset terms exclude commercial use. Those feeds are not activated for this research workflow. Import data only under a source manifest that permits its intended uses.</p>
      <p><a href="https://www.coinbase.com/legal/market_data" target="_blank" rel="noopener noreferrer">Coinbase terms ↗</a> · <a href="https://github.com/binance/binance-public-data/blob/master/TERMS_AND_CONDITIONS.md" target="_blank" rel="noopener noreferrer">Binance dataset terms ↗</a></p></section>
  </div>;
}
