"use client";
import { useCallback, useEffect, useState } from "react";

type Value=Record<string,any>;
async function request(path:string,body?:unknown) {
  const response=await fetch("/api/v1"+path,{method:body===undefined?"GET":"POST",cache:"no-store",
    headers:{"Content-Type":"application/json","Idempotency-Key":crypto.randomUUID()},body:body===undefined?undefined:JSON.stringify(body)});
  const data=await response.json();
  if(!response.ok)throw new Error(data.detail||"Knowledge request failed");
  return data.data;
}
const when=(value:string|undefined)=>value?new Date(value).toLocaleString("en-GB",{timeZone:"UTC"})+" UTC":"Not observed";

export function FinancialBrain() {
  const [state,setState]=useState<Value|null>(null);
  const [question,setQuestion]=useState("What do the latest stored Treasury debt observations establish, what remains unknown, and what additional evidence would be needed before designing a market strategy?");
  const [busy,setBusy]=useState("");
  const [error,setError]=useState("");
  const refresh=useCallback(async()=>setState(await request("/brain")),[]);
  useEffect(()=>{refresh().catch(e=>setError(e.message));const timer=setInterval(()=>refresh().catch(()=>{}),15000);return()=>clearInterval(timer);},[refresh]);
  async function work(kind:"refresh"|"research"|"learn") {
    setError("");setBusy(kind);
    try {
      const job=await request("/brain/"+kind,kind==="research"?{question}:{});
      for(let attempt=0;attempt<250;attempt++) {
        const result=await request("/jobs/"+job.id);
        if(result.state==="failed")throw new Error(result.error?.detail||"The knowledge job failed; its audit entry is preserved.");
        if(result.state==="cancelled")throw new Error("The knowledge job was cancelled.");
        if(result.state==="succeeded"){await refresh();return;}
        await new Promise(resolve=>setTimeout(resolve,1000));
      }
      throw new Error("The job is still running. Refresh status before retrying.");
    }catch(e){setError(e instanceof Error?e.message:"Knowledge operation failed");}
    finally{setBusy("");}
  }
  async function togglePolling() {
    setBusy("policy");setError("");
    try{await request("/brain/policy",{enabled:!state?.polling.enabled});await refresh();}
    catch(e){setError(e instanceof Error?e.message:"Policy update failed");}finally{setBusy("");}
  }
  if(!state)return <section className="panel strategy-findings"><h2>Opening financial memory…</h2>{error&&<p role="alert">{error}</p>}</section>;
  const brief=state.briefs[state.briefs.length-1];
  return <div className="brain-workspace">
    <section className="panel brain-intro"><span className="overline">OBSERVE → REMEMBER → RESEARCH → TEST → LEARN</span><h2>A financial memory that keeps its evidence.</h2>
      <p>Preserve original data, revisions and timing. Add new observations through permitted feeds. Retain measured successes and failures, and test new strategies before promoting them.</p>
      <div className="brain-loop">{["Historical knowledge","Incoming observations","Grounded hypotheses","Evaluated experiments","Experience memory"].map((v,i)=><span key={v}><b>{i+1}</b>{v}</span>)}</div></section>
    {error&&<div className="error-banner" role="alert">{error}</div>}
    <div className="brain-metrics"><section className="panel"><span>Accessible stored versions</span><strong>{state.records.toLocaleString()}</strong></section><section className="panel"><span>Observed record versions</span><strong>{state.observed_versions.toLocaleString()}</strong></section><section className="panel"><span>Preserved revisions</span><strong>{state.revisions.toLocaleString()}</strong></section><section className="panel"><span>Evaluated experiences</span><strong>{state.experiences.length}</strong></section></div>
    <div className="two-col"><section className="panel strategy-findings"><div className="integration-card-title"><h3>Active public-data connector</h3><span className="tag blue">{state.source.status.replaceAll("_"," ").toUpperCase()}</span></div><p>US Treasury · Debt to the Penny. Public macroeconomic release data; this is not a live stock/crypto quote feed.</p>
      <dl className="brain-source"><dt>Latest observation date</dt><dd>{state.source.latest_observation_date||"Not captured"}</dd><dt>Last successful capture</dt><dd>{when(state.source.last_sync_at)}</dd><dt>Background refresh</dt><dd>{state.polling.runtime_enabled&&state.polling.enabled?"Hourly while AEGIS runs":"Paused or runtime not enabled"}</dd><dt>Next scheduled check</dt><dd>{when(state.polling.next_poll_at)}</dd></dl>
      <div className="strategy-actions"><button className="button primary" disabled={!!busy} onClick={()=>work("refresh")}>{busy==="refresh"?"Capturing source…":"Refresh public knowledge"}</button><button className="button secondary" disabled={!!busy} onClick={togglePolling}>{state.polling.enabled?"Pause background refresh":"Enable background refresh"}</button></div>
      <p><a href={state.source.rights_reference} target="_blank" rel="noopener noreferrer">Publisher reuse terms and attribution ↗</a></p></section>
      <section className="panel strategy-findings"><h3>What “learning” means here</h3><p>New facts expand memory; corrections append revisions. Measured strategy failures become scoped experiences. A small numerical macro challenger is fitted to changed Treasury history and compared with a persistence baseline on later data. When a future observation arrives, its forecast error is recorded separately.</p><p><b>The foundation model's weights stay unchanged.</b> Macro challenger updates do not promote trading strategies. A news item or profitable backtest cannot promote a strategy by itself.</p><p>Capture-time availability is an upper bound. Historic observation dates do not prove historic release times.</p></section></div>
    <section className="panel strategy-findings"><div className="integration-card-title"><h3>Measured numerical learning</h3><button className="button secondary" disabled={!!busy} onClick={()=>work("learn")}>{busy==="learn"?"Evaluating challenger…":"Evaluate macro challenger"}</button></div>
      <p>This experiment predicts the next observed Treasury debt balance change. It is not an asset-price or trading-return forecast. New source snapshots trigger a new evaluation; unchanged snapshots reuse the saved one.</p>
      {state.learning_evaluations?.length?(()=>{const e=state.learning_evaluations[state.learning_evaluations.length-1];return <><span className="tag amber">{e.verdict.replaceAll("_"," ").toUpperCase()}</span><dl className="brain-source"><dt>Chronological training / validation / holdout</dt><dd>{e.counts.training} / {e.counts.validation} / {e.counts.holdout}</dd><dt>Holdout mean absolute error · USD (approximate)</dt><dd>{Number(e.holdout_mae_usd).toLocaleString("en-GB",{maximumFractionDigits:0})}</dd><dt>Persistence mean absolute error · USD (approximate)</dt><dd>{Number(e.persistence_mae_usd).toLocaleString("en-GB",{maximumFractionDigits:0})}</dd><dt>Promotion</dt><dd>Not approved · no trading eligibility</dd></dl><details><summary>Inspect frozen learning evaluation</summary><pre>{JSON.stringify({version:e.version,counts:e.counts,windows:e.windows,forecast:e.forecast,snapshot_hash:e.snapshot_hash,limitations:e.limitations},null,2)}</pre></details></>;})():<p>No numerical challenger evaluation has been recorded yet.</p>}</section>
    <section className="panel strategy-command"><span className="overline">RESEARCH FROM STORED EVIDENCE</span><h2>Ask the financial brain.</h2><label>Knowledge question<textarea rows={3} value={question} maxLength={4000} onChange={e=>setQuestion(e.target.value)}/></label><div className="strategy-actions"><button className="button primary" disabled={!!busy||question.trim().length<10} onClick={()=>work("research")}>{busy==="research"?"Interpreting the snapshot…":"Research stored knowledge"}</button><button className="text-button" onClick={()=>refresh().catch(e=>setError(e.message))}>Refresh status</button></div><p className="market-note">Current evidence coverage is limited to stored sources. The answer must distinguish observed facts, unreviewed interpretation and missing information.</p></section>
    {brief&&<section className="panel strategy-findings"><div className="integration-card-title"><h3>Latest saved research</h3><span className="tag">FROZEN EVIDENCE SAMPLE</span></div><p>{brief.question}</p>
      <h4>Deterministic observations</h4>{brief.verified_observations?.map((v:Value,i:number)=><div className="brain-interpretation" key={i}><p><b>{v.metric.replaceAll("_"," ")}</b>: latest stored value {v.latest_value} {v.unit} on {v.latest_date}.</p><p>Across these {v.observation_count} observations ({v.earliest_date} to {v.latest_date}), the sample maximum is {v.maximum_value} {v.unit} on {v.maximum_date}; net change is {v.net_change} {v.unit}. Direction: {v.direction.replaceAll("_"," ")}.</p><small>{v.method}</small></div>)}
      <details><summary>Inspect unreviewed model interpretation</summary><p>{brief.interpretation_gate}</p>{brief.interpretation.interpretations.map((v:Value,i:number)=><div className="brain-interpretation" key={i}><p>{v.text}</p><small>Evidence references: {v.evidence_ids.join(", ")}. Valid references do not establish that an interpretation is correct.</small></div>)}</details>
      <h4>Model-proposed gaps · unreviewed</h4><ul>{brief.interpretation.unknowns.map((v:string)=><li key={v}>{v}</li>)}</ul><h4>Proposed next investigations · unreviewed</h4><ul>{brief.interpretation.next_research.map((v:string)=><li key={v}>{v}</li>)}</ul><details><summary>Inspect exact fact snapshot and model version</summary><pre>{JSON.stringify({facts:brief.facts,model:brief.model,snapshot_hash:brief.snapshot_hash,created_at:brief.created_at},null,2)}</pre></details></section>}
    <section className="panel"><div className="panel-heading"><h2>Latest model-permitted facts</h2><span className="tag">EXACT STORED VALUES</span></div><div className="table-scroll"><table><thead><tr><th>METRIC</th><th>OBSERVATION DATE</th><th>VALUE / UNIT</th><th>AVAILABILITY</th></tr></thead><tbody>{state.facts.map((f:Value)=><tr key={f.id}><td>{f.metric.replaceAll("_"," ")}<small className="cell-detail">{f.data_mode}</small></td><td>{f.period_end}</td><td className="mono">{f.value} {f.unit}</td><td>{f.availability_precision}<small className="cell-detail">Captured {when(f.received_at)}</small></td></tr>)}</tbody></table></div></section>
    <section className="panel strategy-findings"><h3>Experience memory</h3><p>These are evaluated experiment observations. They do not establish universal trading rules and are not inserted retroactively into earlier backtests.</p>{state.experiences.length?state.experiences.slice(-5).reverse().map((e:Value)=><div className="brain-interpretation" key={e.id}><b>{e.verdict.replaceAll("_"," ")}</b><p>{e.reasons.join("; ")||"Candidate needs further evaluation before promotion."}</p><small>{e.data_mode} · recorded {when(e.created_at)} · {e.lesson_scope}</small></div>):<p>No strategy outcomes have been recorded yet.</p>}</section>
    <section className="panel"><div className="panel-heading"><h2>Free-source expansion catalogue</h2><span className="tag">REVIEWED {state.resources.reviewed_at}</span></div><p className="market-note">{state.resources.scope}</p><div className="table-scroll"><table><thead><tr><th>RESOURCE</th><th>COVERAGE / ACCESS</th><th>RIGHTS / SETUP</th><th>IMPLEMENTATION</th></tr></thead><tbody>{state.resources.resources.map((r:Value)=><tr key={r.id}><td><a href={r.url} target="_blank" rel="noopener noreferrer">{r.name} ↗</a></td><td>{r.coverage}<small className="cell-detail">{r.access}</small></td><td>{r.rights}<small className="cell-detail">Needed: {r.setup}</small></td><td>{r.status.replaceAll("_"," ")}</td></tr>)}</tbody></table></div></section>
  </div>;
}
