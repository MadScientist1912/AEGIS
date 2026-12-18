"use client";
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { ArrowLeft, ArrowRight, Check, X } from "lucide-react";
import type { View } from "./workspace-shell";

const preference = "aegis.workspace-tour.v1";
export function isFirstVisit() {
  try { return !localStorage.getItem(preference); } catch { return true; }
}

type Stop = { target: string; title: string; text: string };
const finder: Stop = { target: ".view-finder-trigger", title: "Jump to another view", text: "Use the magnifying glass to find Charts, Company memory or another workspace by name. You can also press Ctrl K or ⌘ K." };
const help: Stop = { target: "#tour-launch", title: "Come back to the guide", text: "Select the question mark whenever you want another walkthrough of the view you’re using." };
const deskStops: Stop[] = [
  { target: ".desk-hero h1", title: "Welcome to AEGIS", text: "Day trading brings your paper account and market research together. The feed status below the title tells you whether the trial is waiting for intraday prices." },
  { target: "[data-tour=balance]", title: "Read your paper account", text: "See how the fund has moved since the trial began. Select any figure to see how it’s calculated or when a risk control applies." },
  { target: "[data-tour=history]", title: "Explore price history", text: "Choose a currency pair and a time range to change the chart. These are published daily reference rates. View data opens the exact observations." },
  { target: "[data-tour=forecasts]", title: "Find forecasts and signals", text: "Open Forecasts & signals to choose a dataset, explore projected prices and inspect historical buy or sell signals. Replay this tour anytime using the question mark." }
];
const chartsStop: Stop = { target: "[aria-label='Chart workspace']", title: "Find the right chart", text: "AEGIS forecasts & signals lets you choose price history and inspect a projection. The TradingView tab opens the external market charts." };
function stopsFor(view: View): Stop[] {
  if (view === "Day trading") return deskStops;
  const intro = { target: ".terminal-heading h1", title: "Welcome to AEGIS", text: "You’re in "+view+". The current view is named in the top bar. Day trading holds the paper account, and Charts holds price forecasts and historical signals." };
  return view === "Charts" ? [intro,chartsStop,finder,help] : [intro,finder,help];
}

type Bounds = { left: number; top: number; width: number; height: number };
export function WorkspaceTour({view,onClose}: {view:View; onClose:()=>void}) {
  const [index,setIndex] = useState(0);
  const dialog = useRef<HTMLDialogElement>(null), card = useRef<HTMLElement>(null);
  const nextButton = useRef<HTMLButtonElement>(null);
  const [anchor,setAnchor] = useState<Bounds|null>(null);
  const [position,setPosition] = useState<{left:number;top:number}>();
  const stops = stopsFor(view), step = stops[index] ?? stops[0], last = index === stops.length-1;
  const finish = (result: "skipped" | "completed") => {
    try { localStorage.setItem(preference,result); } catch { /* Storage can be disabled. */ }
    onClose();
  };
  useLayoutEffect(() => {
    const el = dialog.current!;
    const before = document.activeElement as HTMLElement | null, startX = window.scrollX, startY = window.scrollY;
    el.showModal();
    nextButton.current?.focus({preventScroll:true});
    return () => {
      el.close();
      window.scrollTo({left:startX,top:startY,behavior:"instant"});
      const focus = before && before !== document.body && !before.closest("[inert]") && before.getClientRects().length ? before : document.getElementById("tour-launch");
      focus?.focus({preventScroll:true});
    };
  },[]);
  useEffect(() => {
    const closeOnNavigation = () => onClose();
    window.addEventListener("hashchange",closeOnNavigation);
    return () => window.removeEventListener("hashchange",closeOnNavigation);
  },[onClose]);

  useLayoutEffect(() => {
    const page = document.querySelector("main")!;
    let lastTarget: Element|null = null, frame = 0;
    const place = () => {
      if (!card.current) return;
      const target = document.querySelector(step.target);
      const w = window.innerWidth, h = window.innerHeight, gap = 15;
      const cw = card.current.offsetWidth, ch = card.current.offsetHeight;
      if (target && target !== lastTarget) {
        lastTarget = target;
        const r = target.getBoundingClientRect();
        const available = w<=700 ? h-ch-30 : h-20;
        if (r.top < 57 || r.bottom > available) {
          target.scrollIntoView({block:"center",behavior:"instant"});
          if (w<=700 && target.getBoundingClientRect().bottom > available) {
            window.scrollBy({top:target.getBoundingClientRect().bottom-available,behavior:"instant"});
          }
        }
      }
      const r = target?.getBoundingClientRect();
      const clamp = (v:number, min:number, max:number) => Math.max(min,Math.min(v,max));
      let left=w-cw-gap, top=h-ch-gap;
      if(r && w>700){
        left = r.right+cw+2*gap <= w ? r.right+gap : clamp(r.left+24,gap,w-cw-gap);
        top = left >= r.right ? r.top-8 : r.bottom+gap;
        if(top+ch+gap>h && left<r.right) top = r.top-ch-gap;
        top = clamp(top,gap,h-ch-gap);
      }
      setPosition(old=>old?.left===left&&old.top===top ? old : {left,top});
      if(r && r.width>0 && r.height>0) {
        const box={left:r.left-4,top:r.top-4,width:r.width+8,height:r.height+8};
        setAnchor(old=>old && old.left===box.left && old.top===box.top && old.width===box.width && old.height===box.height ? old : box);
      } else setAnchor(null);
    };
    const schedule = () => { cancelAnimationFrame(frame); frame=requestAnimationFrame(place); };
    const sizes = new ResizeObserver(schedule);
    sizes.observe(card.current!); sizes.observe(page);
    const changes = new MutationObserver(schedule);
    changes.observe(page,{childList:true,subtree:true});
    place(); window.addEventListener("resize",schedule); window.addEventListener("scroll",schedule,true);
    return () => { sizes.disconnect(); changes.disconnect(); window.removeEventListener("resize",schedule); window.removeEventListener("scroll",schedule,true); cancelAnimationFrame(frame); };
  },[step.target]);

  return <dialog ref={dialog} className="workspace-tour" aria-label="AEGIS workspace tour"
    onKeyDown={e=>{
      if(e.key!=="Tab") return;
      const buttons=e.currentTarget.querySelectorAll("button");
      const first=buttons[0], final=buttons[buttons.length-1];
      if(e.shiftKey && document.activeElement===first){e.preventDefault();final.focus();}
      else if(!e.shiftKey && document.activeElement===final){e.preventDefault();first.focus();}
    }}
    onCancel={e=>{e.preventDefault();finish("skipped");}}>
    {anchor && <div className="tour-anchor" style={anchor} aria-hidden="true"/>}
    <section className="tour-card" ref={card} style={position}>
      <div className="tour-brand"><img src="/aegis-logo.svg#wordmark" alt="AEGIS" width="85" height="26"/><span>Workspace guide</span>
        <button className="tour-close" aria-label="Skip tour" onClick={()=>finish("skipped")}><X size={17}/></button></div>
      <div className="tour-content" aria-live="polite" aria-atomic="true">
        <small>Step {index+1} of {stops.length}</small><h2>{step.title}</h2><p>{!anchor && view==="Day trading" && index>0 ?
          "This control appears when the paper account is available. Continue the guide, or close it and check the account status on Day trading." : step.text}</p>
      </div>
      <div className="tour-progress" aria-hidden="true">{stops.map((s,i)=><i key={s.target} className={i<=index?"visited":""}/>)}</div>
      <footer>{index===0?<button className="tour-back" onClick={()=>finish("skipped")}>Skip for now</button>:
        <button className="tour-back" onClick={()=>setIndex(index-1)}><ArrowLeft size={14}/>Back</button>}
        <button ref={nextButton} className="button primary" onClick={()=>last?finish("completed"):setIndex(index+1)}>
          {last?"Finish tour":"Next"}{last?<Check size={15}/>:<ArrowRight size={15}/>}</button></footer>
    </section>
  </dialog>;
}
