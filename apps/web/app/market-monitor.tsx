"use client";
import { useEffect, useMemo, useRef, useState } from "react";
import { Activity, ArrowUpRight, ChartNoAxesCombined, ListFilter } from "lucide-react";
import type { ECharts } from "echarts";
import { request } from "../lib/client";

type Point = { date: string; close: string };
type Pair = { id: string; symbol: string; unit: string; points: Point[] };
type Tape = { series: Pair[]; captured_at: string | null; source_url: string };
const windows = { "1M": 30, "3M": 90, "6M": 180, "1Y": 365 };
const day = 86400000;
const dateLabel = (s: string) => new Intl.DateTimeFormat("en-GB", { month:"short", day:"numeric", timeZone:"UTC" }).format(new Date(s));
function change(points: Point[]) {
  return points.length > 1 ? (Number(points.at(-1)!.close) / Number(points[0].close) - 1) * 100 : null;
}
const percent = (n: number | null) => n === null ? "—" : (n > 0 ? "+" : "") + n.toFixed(2) + "%";
const tone = (n: number | null) => n === null || n === 0 ? "" : n > 0 ? "positive" : "negative";

function Spark({ points }: { points: Point[] }) {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const el = ref.current, ctx = el?.getContext("2d");
    if (!el || !ctx) return;
    const values = points.slice(-20).map(p => Number(p.close));
    const lo = Math.min(...values), span = Math.max(...values) - lo;
    ctx.clearRect(0,0,el.width,el.height); ctx.strokeStyle = getComputedStyle(el).color; ctx.lineWidth = 2.4;
    ctx.beginPath(); values.forEach((v,i) => {
      const x = 2 + i * 96 / Math.max(1,values.length-1), y = span ? 35 - (v-lo)*30/span : 20;
      if (i === 0) ctx.moveTo(x,y); else ctx.lineTo(x,y);
    }); ctx.stroke();
  },[points]);
  return <canvas ref={ref} width={100} height={40} aria-hidden="true" className={"fx-spark " + tone(change(points.slice(-20)))}/>;
}

function Trace({points, light, symbol}:{points:Point[]; light:boolean; symbol:string}) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    let chart:ECharts | undefined, stopped=false;
    const observer = new ResizeObserver(() => chart?.resize());
    if (ref.current) observer.observe(ref.current);
    async function render() {
      const echarts = await import("echarts");
      if (!ref.current || stopped) return;
      chart = echarts.init(ref.current);
      const ink = light ? "#006c9a" : "#66d8ff", muted = light ? "#4d6174" : "#99aec6";
      const last = points.at(-1)!;
      chart.setOption({
        animation: !matchMedia("(prefers-reduced-motion: reduce)").matches, animationDuration: 390,
        grid:{left:6,right:64,top:15,bottom:29}, textStyle:{fontFamily:"Consolas, monospace"},
        tooltip:{trigger:"axis",renderMode:"richText",confine:true,backgroundColor:light?"#fcfdff":"#19273d",
          borderColor:ink,textStyle:{color:light?"#19283b":"#eef6ff"},axisPointer:{type:"line",lineStyle:{color:ink,type:"dotted"}}},
        xAxis:{type:"category",data:points.map(p=>p.date),boundaryGap:false,axisLine:{show:false},axisTick:{show:false},
          axisLabel:{formatter:dateLabel,color:muted,fontSize:10,hideOverlap:true,interval:Math.max(1,Math.ceil(points.length/5))-1}},
        yAxis:{type:"value",scale:true,position:"right",splitNumber:4,axisLabel:{color:muted,fontSize:10},
          splitLine:{lineStyle:{type:"dashed",color:light?"#c9d6e6":"#29374d"}}},
        series:[{name:symbol,type:"line",data:points.map(p=>Number(p.close)),showSymbol:false,symbolSize:6,
          lineStyle:{width:2.2,color:ink},itemStyle:{color:ink},areaStyle:{color:new echarts.graphic.LinearGradient(0,0,0,1,[
            {offset:0,color:light?"#42c8f24a":"#2fb5ff55"},{offset:1,color:"#5266d903"}])},
          markPoint:{silent:true,symbol:"circle",symbolSize:7,label:{show:false},data:[{coord:[last.date,Number(last.close)]}]}}]
      });
    }
    void render(); return () => { stopped=true; observer.disconnect(); chart?.dispose(); };
  },[points,light,symbol]);
  return <div ref={ref} className="fx-trace" role="img" aria-label={symbol+" daily reference rates from "+points[0].date+" to "+points.at(-1)!.date}/>;
}

export function MarketMonitor({light}:{light:boolean}) {
  const [tape,setTape] = useState<Tape | null>(null), [error,setError] = useState("");
  const [symbol,setSymbol] = useState("EUR/USD"), [period,setPeriod] = useState<keyof typeof windows>("3M");
  useEffect(() => {
    let generation=0;
    const load = async () => {
      const ticket=++generation;
      try {
        const result=await request("/prices/watchlist") as Tape;
        if (ticket===generation) {
          setTape(old=>old && old.captured_at===result.captured_at ? old : result); setError("");
        }
      } catch(e) { if(ticket===generation){setTape(null);setError(e instanceof Error?e.message:"Reference prices unavailable.");} }
    };
    void load(); window.addEventListener("focus",load);
    const timer=window.setInterval(load,30000);
    return ()=>{generation++;clearInterval(timer);window.removeEventListener("focus",load);};
  },[]);
  const pair=tape?.series.find(p=>p.symbol===symbol) ?? tape?.series[0];
  const points=useMemo(()=>{
    if(!pair)return [];
    const since=Date.parse(pair.points.at(-1)!.date)-windows[period]*day;
    return pair.points.filter(p=>Date.parse(p.date)>=since);
  },[pair,period]);
  const last=points.at(-1), delta=change(points);
  return <div className="fx-grid">
    <section className="panel fx-panel"><div className="desk-panel-head"><h2><ChartNoAxesCombined size={17}/>Price history</h2>
      <span className="mono-label">Daily reference</span></div>
      {pair && last ? <>
        <div className="fx-quote" data-tour="history"><div><div className="pair-name"><select aria-label="Chart currency pair" value={pair.symbol} onChange={e=>setSymbol(e.target.value)}>
          {tape?.series.map(p=><option key={p.id} value={p.symbol}>{p.symbol}</option>)}</select><small>{pair.unit}</small></div>
          <div className="fx-price">{last.close}<span className={tone(delta)}>{percent(delta)} <small>/{period}</small></span></div></div>
          <div className="range-switch" aria-label="Price history range">{(Object.keys(windows) as (keyof typeof windows)[]).map(k=>
            <button key={k} aria-pressed={period===k} onClick={()=>setPeriod(k)} title={windows[k]+" calendar days"}>{k}</button>)}</div>
        </div>
        <Trace points={points} light={light} symbol={pair.symbol}/>
        <div className="fx-foot"><span>ECB · {last.date}</span><details key={pair.id+period}><summary>View data</summary>
          <div className="fx-observations"><table><thead><tr><th>Date</th><th>{pair.unit}</th></tr></thead><tbody>
            {[...points].reverse().map(p=><tr key={p.date}><td>{p.date}</td><td>{p.close}</td></tr>)}</tbody></table></div>
        </details></div>
      </> : <div className="fx-empty" data-tour="history"><Activity size={24}/><h3>{error?"Reference data unavailable":tape?"No stored reference rates":"Loading reference rates…"}</h3>
        {error&&<p role="alert">{error}</p>}{tape&&<a href="#charts">Open Charts to load ECB history <ArrowUpRight size={13}/></a>}</div>}
    </section>
    <section className="panel watch-panel"><div className="desk-panel-head"><h2><ListFilter size={17}/>Currency watchlist</h2>
      {tape&&<span className="mono-label">{tape.series.length} pairs</span>}</div>
      <div className="watch-columns"><span>Pair</span><span>Trend</span><span>Rate</span><span>Change</span></div>
      {tape?.series.map(row=>{const movement=change(row.points.slice(-2));return <button key={row.id} className="watch-row"
        aria-label={"Select "+row.symbol} aria-pressed={pair?.id===row.id} onClick={()=>setSymbol(row.symbol)}>
        <b>{row.symbol}</b><Spark key={row.id+light} points={row.points}/><span>{row.points.at(-1)!.close}</span><span className={tone(movement)}>{percent(movement)}</span>
      </button>;})}
      <div className="watch-note">{tape?.series.length ? <>Select a pair to chart it. Change is measured from the previous published rate. <a href={tape.source_url} target="_blank" rel="noreferrer">ECB source ↗</a></> :
        "This watchlist uses stored ECB observations."}</div>
    </section>
  </div>;
}
