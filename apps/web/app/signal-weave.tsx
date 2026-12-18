"use client";
import { useEffect, useRef } from "react";

// An abstract wire surface for the brand, drawn independently of the price chart.
export function SignalWeave() {
  const canvas = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const el = canvas.current, ctx = el?.getContext("2d");
    if (!el || !ctx) return;
    const hero = el.parentElement!;
    const motion = matchMedia("(prefers-reduced-motion: reduce)");
    let tilt = 0, frame = 0;
    function draw() {
      if (!el || !ctx) return;
      const w = el.clientWidth, h = el.clientHeight;
      if (!w || !h) return;
      const dpr = Math.min(devicePixelRatio || 1, 2);
      if (el.width !== Math.round(w*dpr) || el.height !== Math.round(h*dpr)) {
        el.width = Math.round(w*dpr); el.height = Math.round(h*dpr);
      }
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, w, h);
      const point = (u: number, v: number) => {
        const ridge = Math.exp(-Math.pow((u - .66 + v*.15) * 5.8, 2));
        const swell = Math.sin(u*8.4 - v*2.9 + tilt*.17);
        return [w*(-.06 + u*.98 + v*.22), h*(.76 - v*.31 - ridge*(.37 + v*.2) + swell*(.13 + v*.07) + tilt*(v-.5)*.05)];
      };
      const color = ctx.createLinearGradient(0, h, w, 0);
      color.addColorStop(0,"#33668c"); color.addColorStop(.37,"#44d6ff");
      color.addColorStop(.67,"#9b9cff"); color.addColorStop(1,"#a96dff");
      ctx.strokeStyle = color;
      for (let row = 0; row <= 40; row++) {
        const v = row/40;
        ctx.beginPath(); ctx.lineWidth = row%5===0 ? 1.15 : .75; ctx.globalAlpha = .33 + .47*(1-v);
        for (let col = 0; col <= 84; col++) {
          const [x,y] = point(col/84,v); if (col) ctx.lineTo(x,y); else ctx.moveTo(x,y);
        }
        ctx.stroke();
      }
      ctx.lineWidth = .72;
      for (let col = 0; col <= 66; col++) {
        ctx.beginPath(); ctx.globalAlpha = col%5===0 ? .46 : .18;
        for (let row=0; row<=30; row++) {
          const [x,y] = point(col/66,row/30); if (row) ctx.lineTo(x,y); else ctx.moveTo(x,y);
        }
        ctx.stroke();
      }
      ctx.globalAlpha = 1;
    }
    const schedule = () => { cancelAnimationFrame(frame); frame = requestAnimationFrame(draw); };
    const move = (e: PointerEvent) => {
      if (motion.matches || e.pointerType !== "mouse") return;
      const rect = hero.getBoundingClientRect();
      tilt = 2*(e.clientX-rect.left)/rect.width-1; schedule();
    };
    const reset = () => { tilt = 0; schedule(); };
    const observer = new ResizeObserver(schedule);
    observer.observe(el); motion.addEventListener("change",reset);
    hero.addEventListener("pointermove",move); hero.addEventListener("pointerleave",reset);
    return () => { observer.disconnect(); motion.removeEventListener("change",reset); hero.removeEventListener("pointermove",move); hero.removeEventListener("pointerleave",reset); cancelAnimationFrame(frame); };
  },[]);
  return <canvas ref={canvas} className="signal-weave" aria-hidden="true"/>;
}
