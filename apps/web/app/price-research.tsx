"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import type { ECharts } from "echarts";

type Value = Record<string, any>;
async function api(path: string, body?: unknown) {
  const response = await fetch("/api/v1"+path, {method:body===undefined?"GET":"POST", cache:"no-store",
    headers:{"Content-Type":"application/json","Idempotency-Key":crypto.randomUUID()},body:body===undefined?undefined:JSON.stringify(body)});
  const value = await response.json();
  if (!response.ok) throw new Error(value.detail || "Price research request failed");
  return value.data;
}
const num = (value: unknown, digits=5) => Number(value).toLocaleString("en-GB",{maximumFractionDigits:digits});

function ForecastChart({report, light}: {report: Value; light: boolean}) {
  const container = useRef<HTMLDivElement>(null);
  useEffect(()=>{
    let chart: ECharts | undefined, stopped=false;
    const observer = new ResizeObserver(()=>{
      chart?.resize();
      const narrow=(container.current?.clientWidth||0)<600;
      chart?.setOption({grid:{left:narrow?48:65,right:narrow?15:30,top:narrow?100:55},legend:{textStyle:{fontSize:narrow?10:12}}});
    });
    if(container.current) observer.observe(container.current);
    async function draw(){
      const echarts=await import("echarts");
      if(stopped||!container.current) return;
      chart=echarts.init(container.current);
      const narrow=container.current.clientWidth<600;
      const history=report.history.slice(-250), count=history.length, future=report.evaluation.future;
      const labels=[...history.map((p:Value)=>p.date.slice(0,10)),...future.map((p:Value)=>"+"+p.step+" obs")];
      const padding=Array(count-1).fill(null), last=Number(history[count-1].close);
      const colour=light?"#36435b":"#9daec9";
      const markers=report.evaluation.signals.events.filter((e:Value)=>e.action!=="HOLD"&&history.some((p:Value)=>p.date===e.date));
      chart.setOption({animation:false,backgroundColor:"transparent",aria:{enabled:true},
        grid:{left:narrow?48:65,right:narrow?15:30,top:narrow?100:55,bottom:90},legend:{top:5,textStyle:{color:colour,fontSize:narrow?10:12},data:["Observed reference","Forecast","Range lower","Range upper","BUY","SELL"]},
        tooltip:{trigger:"axis",confine:true,renderMode:"richText",valueFormatter:(v:unknown)=>v===null?"—":num(v)},
        xAxis:{type:"category",data:labels,boundaryGap:false,axisLabel:{color:colour,hideOverlap:true}},
        yAxis:{type:"value",scale:true,axisLabel:{color:colour},splitLine:{lineStyle:{color:light?"#e4e9f1":"#283243"}}},
        dataZoom:[{type:"inside",start:35,end:100},{type:"slider",bottom:20,start:35,end:100,textStyle:{color:colour}}],
        series:[{name:"Observed reference",type:"line",data:[...history.map((p:Value)=>Number(p.close)),...future.map(()=>null)],showSymbol:false,lineStyle:{color:"#7b9fff",width:2},itemStyle:{color:"#7b9fff"}},
          {name:"Forecast",type:"line",data:[...padding,last,...future.map((p:Value)=>Number(p.price))],showSymbol:false,lineStyle:{color:"#edb65b",type:"dashed",width:2},itemStyle:{color:"#edb65b"},
            markLine:{silent:true,symbol:"none",label:{show:false},lineStyle:{color:"#a1aabd",type:"dotted"},data:[{xAxis:count-1}]}},
          ...["lower","upper"].map((side)=>({name:"Range "+side,type:"line",data:[...padding,last,...future.map((p:Value)=>Number(p[side]))],showSymbol:false,lineStyle:{color:"#edb65b",opacity:.45,type:"dotted"},itemStyle:{color:"#edb65b"}})),
          ...["BUY","SELL"].map(action=>({name:action,type:"scatter",symbol:action==="BUY"?"triangle":"diamond",symbolSize:12,
            data:markers.filter((e:Value)=>e.action===action).map((e:Value)=>[e.date.slice(0,10),Number(e.price)]),
            itemStyle:{color:action==="BUY"?"#37c99b":"#ed7184"},label:{show:true,formatter:action,position:action==="BUY"?"bottom":"top",fontSize:10,color:action==="BUY"?"#37c99b":"#ed7184"}}))]});
    }
    draw();return()=>{stopped=true;observer.disconnect();chart?.dispose();};
  },[report,light]);
  return <div ref={container} className="price-forecast-chart" role="img" aria-label={`${report.symbol} historical prices, empirical forecast range and simulated buy/sell decisions`}/>;
}

export function PriceResearch({light}: {light:boolean}) {
  const [state,setState]=useState<Value>({datasets:[],reports:[]});
  const [dataset,setDataset]=useState("");
  const [horizon,setHorizon]=useState(5);
  const [cost,setCost]=useState("10");
  const [report,setReport]=useState<Value|null>(null);
  const [busy,setBusy]=useState("");
  const [error,setError]=useState("");
  const refresh=useCallback(async()=>{const s=await api("/prices");setState(s);return s;},[]);
  useEffect(()=>{let alive=true;refresh().then(async s=>{
    if(!alive)return;
    setDataset(s.datasets.find((d:Value)=>d.symbol==="EUR/USD")?.id||"");
    const latest=s.reports.at(-1);
    if(latest){const r=await api("/prices/forecast/"+latest.id);if(alive){setReport(r);setDataset(r.dataset_id);setHorizon(r.horizon);setCost(r.one_way_cost_bps);}}
  }).catch(e=>alive&&setError(e.message));return()=>{alive=false;};},[refresh]);
  async function capture(){
    setBusy("Downloading the ECB archive and preserving its source evidence…");setError("");
    try{const job=await api("/prices/refresh",{});
      for(let i=0;i<130;i++){
        const j=await api("/jobs/"+job.id);
        if(j.state==="failed")throw new Error(j.error?.detail||"ECB capture failed");
        if(j.state==="cancelled")throw new Error("Capture cancelled");
        if(j.state==="succeeded"){const s=await refresh();setDataset(s.datasets.find((d:Value)=>d.symbol==="EUR/USD")?.id||"");setReport(null);return;}
        await new Promise(r=>setTimeout(r,1000));
      }throw new Error("Capture is still running. Reload before retrying.");
    }catch(e){setError(e instanceof Error?e.message:"Capture failed");}finally{setBusy("");}
  }
  async function forecast(){setBusy("Selecting on validation, calibrating ranges and testing the untouched holdout…");setError("");
    try{const r=await api("/prices/forecast",{dataset_id:dataset,horizon,one_way_cost_bps:cost});setReport(r);await refresh();}
    catch(e){setError(e instanceof Error?e.message:"Forecast failed");}finally{setBusy("");}}
  const evaluation=report?.evaluation;
  const endpoint=evaluation?.future.at(-1);
  return <div className="strategy-workspace price-workspace">
    <section className="panel strategy-command"><h2>Build a price forecast</h2>
      <p>Choose a dataset and how far ahead to look. The chart shows a projected price range and marks simulated buys and sells on the historical series. The ECB publishes daily reference rates.</p>
      <div className="strategy-actions"><button className="button secondary" onClick={capture} disabled={!!busy}>Refresh free ECB history</button><span className="tag blue">8 EURO CURRENCY PAIRS · DAILY REFERENCE</span></div>
      <div className="market-controls"><label>Price dataset<select aria-label="Forecast price dataset" value={dataset} onChange={e=>{setDataset(e.target.value);setReport(null);}}><option value="">Select captured history…</option>{state.datasets.map((d:Value)=><option key={d.id} value={d.id}>{d.symbol} · {d.observations} observations · {d.data_mode==="synthetic"?"SYNTHETIC DEMO":"historical"}</option>)}</select></label>
        <label>Forecast horizon<select value={horizon} onChange={e=>setHorizon(Number(e.target.value))}><option value={1}>1 observation</option><option value={5}>5 observations</option><option value={20}>20 observations</option></select></label>
        <label>Assumed cost per side (bp)<input aria-label="One-way research cost" type="number" min="0.01" max="100" step="0.01" value={cost} onChange={e=>setCost(e.target.value)}/></label>
        <button className="button primary" disabled={!!busy||!dataset} onClick={forecast}>Generate forecast & signals</button></div>
      <p className="market-note">Source: <a href="https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html" target="_blank" rel="noopener noreferrer">European Central Bank ↗</a>. Original data is available free from the ECB. Forecasts, ranges and strategy calculations are AEGIS modifications. Imported permitted OHLC datasets from Strategy lab also appear here.</p>
    </section>
    {busy&&<div className="context-strip" role="status">{busy}</div>}{error&&<div className="error-banner" role="alert">{error}</div>}
    {!report&&!busy&&<section className="panel strategy-findings"><h3>Start with real forex history</h3><p>Refresh free ECB history, select a pair, then generate a forecast. No account or key is needed. Stock, crypto and options price feeds are not connected by this source.</p></section>}
    {!!state.reports.length&&<section className="section-toolbar"><label>Saved chart <select aria-label="Saved price forecast" value={report?.id||""} onChange={async e=>{setError("");try{const r=await api("/prices/forecast/"+e.target.value);setReport(r);setDataset(r.dataset_id);setHorizon(r.horizon);setCost(r.one_way_cost_bps);}catch(e){setError(e instanceof Error?e.message:"Could not open chart");}}}><option value="" disabled>Select a saved forecast…</option>{[...state.reports].reverse().map((r:Value)=><option key={r.id} value={r.id}>{r.symbol} · {r.horizon} obs · {new Date(r.created_at).toLocaleString("en-GB",{timeZone:"UTC"})} UTC</option>)}</select></label></section>}
    {report&&evaluation&&<>
      <section className="panel"><div className="panel-heading"><h2>{report.symbol} · price forecast</h2><span className="tag amber">{report.data_mode==="synthetic"?"SYNTHETIC DEMO":"HISTORICAL RECONSTRUCTION"}</span></div>
        <div className="price-chart-meta"><span>As of {report.as_of.slice(0,10)} · {report.unit}</span><span>{evaluation.model.name} · {report.horizon} future observations</span></div>
        <ForecastChart report={report} light={light}/><p className="market-note">Gold dashed = forecast; dotted = nominal 90% empirical error range. Green triangles = simulated BUY decisions; red diamonds = simulated SELL exits. Markers use only earlier observations; fills are modelled at the next reference observation. Drag or scroll to zoom. Future steps are observation counts, not invented trading dates.</p></section>
      <div className="strategy-signal-grid"><section className="panel"><span className="overline">PROJECTED REFERENCE PRICE</span><h2>{num(endpoint.price)}</h2><p>Range {num(endpoint.lower)} – {num(endpoint.upper)} · {evaluation.direction}. Statistical baseline, without LLM-generated prices.</p></section>
        <section className="panel"><span className="overline">LATEST HISTORICAL SIGNAL</span><h2>{evaluation.research_action}</h2><p>Raw 20/60 trend rule: {evaluation.signals.next_action}. Long/flat simulation; SELL means exit, not open a short.</p></section>
        <section className="panel"><span className="overline">LIVE ACTION</span><h2>ABSTAIN</h2><p>Reference/archive input. No fresh executable bid/ask, validated live strategy or execution mandate. Options contracts are not priced here.</p></section></div>
      <section className="panel strategy-findings"><h3>Did the forecast and signals earn trust?</h3><div className="price-metrics"><div><small>Holdout forecast MAE</small><strong>{num(evaluation.holdout.mae)}</strong></div><div><small>Persistence baseline MAE</small><strong>{num(evaluation.holdout.persistence_mae)}</strong></div><div><small>Holdout range coverage</small><strong>{num(Number(evaluation.holdout.range_coverage)*100,1)}%</strong></div><div><small>Simulated return after costs</small><strong>{num(evaluation.signals.net_return_percent,2)}%</strong></div></div>
        <p>Buy/hold reference: {num(evaluation.signals.buy_hold_percent,2)}%. Completed simulated trades: {evaluation.signals.completed_trades}. Model selection uses validation only; range calibration and final holdout are separate. Overlapping forecast targets are dependent; coverage is not guaranteed.</p>
        <ul>{evaluation.rejection_reasons.map((r:string)=><li key={r}>{r}</li>)}</ul><p>{evaluation.signals.assumptions}</p><span className="tag amber">NOT PROMOTED TO TRADING</span>
        <details><summary>Inspect exact source snapshot, split windows and calculations</summary><pre>{JSON.stringify({...report,history:undefined,evaluation:{...evaluation,signals:{...evaluation.signals,events:undefined}}},null,2)}</pre></details></section>
      <section className="panel"><div className="panel-heading"><h2>Recent simulated decisions</h2><span className="tag">HOLDOUT ONLY</span></div><div className="table-scroll"><table><thead><tr><th>OBSERVATION</th><th>EXACT REFERENCE PRICE</th><th>DECISION</th><th>NEXT REFERENCE FILL PROXY</th></tr></thead><tbody>{evaluation.signals.events.slice(-20).reverse().map((e:Value)=><tr key={e.date}><td>{e.date.slice(0,10)}</td><td>{e.price}</td><td>{e.action}</td><td>{e.fill_date?.slice(0,10)||"—"}</td></tr>)}</tbody></table></div></section>
    </>}
  </div>;
}
