"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Activity, ArrowDownLeft, ArrowRight, BookOpen, Boxes, BrainCircuit, BriefcaseBusiness,
  ChartCandlestick, ChartNoAxesCombined, Check, ChevronRight, CircleHelp, Clock3, Database,
  FlaskConical, Globe2, History, Layers3, LayoutDashboard, Menu, Moon, Network, Radio,
  Search, ShieldCheck, SquareTerminal, Sun, Telescope, X } from "lucide-react";
import type { LucideIcon } from "lucide-react";

export type View = "Day trading" | "Charts" | "Portfolio" | "Trading desk" | "Overview" | "Company memory" |
  "Financial brain" | "Strategy lab" | "Memory" | "Investigations" | "Research" | "Integrations" | "Sources" | "Audit trail";

type Destination = { name: View; icon: LucideIcon };
const groups: { title: string; items: Destination[] }[] = [
  { title: "Markets", items: [
    { name: "Day trading", icon: ChartNoAxesCombined }, { name: "Charts", icon: ChartCandlestick },
    { name: "Portfolio", icon: BriefcaseBusiness }, { name: "Trading desk", icon: SquareTerminal }] },
  { title: "Intelligence", items: [
    { name: "Overview", icon: LayoutDashboard }, { name: "Company memory", icon: Layers3 },
    { name: "Financial brain", icon: BrainCircuit }, { name: "Strategy lab", icon: FlaskConical },
    { name: "Memory", icon: Database }, { name: "Investigations", icon: Telescope }, { name: "Research", icon: BookOpen }] },
  { title: "System", items: [
    { name: "Sources", icon: Radio }, { name: "Integrations", icon: Network }, { name: "Audit trail", icon: History }] },
];
const destinations = groups.flatMap(group => group.items);
export const routeFor = (view: View) => "#" + view.toLowerCase().replaceAll(" ", "-");
export const viewFor = (hash: string): View => destinations.find(item => routeFor(item.name) === hash)?.name ?? "Day trading";

type SidebarProps = { view: View; mobile: boolean; open: boolean; close: () => void;
  navigate: (view: View) => void; guide: () => void; version?: string };

export function WorkspaceSidebar({ view, mobile, open, close, navigate, guide, version }: SidebarProps) {
  const closeButton = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (!mobile || !open) return;
    const trigger = document.getElementById("workspace-menu");
    closeButton.current?.focus();
    const escape = (e: KeyboardEvent) => { if (e.key === "Escape") close(); };
    document.addEventListener("keydown", escape);
    return () => { document.removeEventListener("keydown", escape); trigger?.focus(); };
  }, [mobile, open, close]);
  return <>
    {mobile && open && <button tabIndex={-1} className="nav-scrim" onClick={close} aria-label="Close navigation"/>}
    <aside id="workspace-navigation" className={"sidebar terminal-nav" + (open ? " expanded" : "")}
      inert={mobile && !open ? true : undefined} aria-hidden={mobile && !open ? true : undefined}>
      <a className="terminal-brand" href={routeFor("Overview")} onClick={e => { e.preventDefault(); navigate("Overview"); }} aria-label="AEGIS overview">
        <img className="brand-wordmark" src="/aegis-logo.svg" alt="AEGIS" width="142" height="48"/>
        <span className="release">v4.2</span>
      </a>
      {mobile && open && <button ref={closeButton} className="icon-button nav-close" onClick={close} aria-label="Dismiss menu"><X size={17}/></button>}
      <nav aria-label="Workspace views">{groups.map(group => <div className="nav-group" key={group.title}>
        <p>{group.title}</p>{group.items.map(({name, icon: Icon}) =>
          <button key={name} onClick={() => navigate(name)} aria-current={view === name ? "page" : undefined}
            className={"nav-item" + (view === name ? " selected" : "")}>
            <Icon size={16}/><span>{name}</span>{view === name && <ChevronRight size={14} className="nav-chevron"/>}
          </button>)}
      </div>)}</nav>
      <div className="terminal-owner"><button className="sidebar-link" onClick={guide}><CircleHelp size={15}/>Workspace guide<ChevronRight size={13}/></button>
        <div className="owner"><span className="owner-icon"><ShieldCheck size={17}/></span><div><b>Workspace owner</b>
          <small>Local session{version ? " · " + version : ""}</small></div></div></div>
    </aside>
  </>;
}

function UtcClock() {
  const [clock, setClock] = useState("");
  useEffect(() => {
    const format = new Intl.DateTimeFormat("en-GB", { timeZone: "UTC", hour: "2-digit", minute: "2-digit", second: "2-digit" });
    const update = () => setClock(format.format(new Date()));
    update(); const timer = window.setInterval(update, 1000); return () => clearInterval(timer);
  }, []);
  return <span className="terminal-clock"><Clock3 size={13}/><span>{clock || "––:––:––"} UTC</span></span>;
}

function ViewFinder({ view, navigate, locked }: { view: View; navigate: (v: View) => void; locked: boolean }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const input = useRef<HTMLInputElement>(null);
  const [query, setQuery] = useState("");
  const [active, setActive] = useState(0);
  const matches = destinations.filter(d => d.name.toLowerCase().includes(query.trim().toLowerCase()));
  const open = useCallback(() => {
    if (locked || !dialog.current || dialog.current.open) return;
    setQuery(""); setActive(0); dialog.current.showModal(); input.current?.focus();
  }, [locked]);
  useEffect(() => {
    const shortcut = (event: KeyboardEvent) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k" && !locked) {
        event.preventDefault();
        if (dialog.current?.open) dialog.current.close(); else open();
      }
    };
    document.addEventListener("keydown", shortcut);
    return () => document.removeEventListener("keydown", shortcut);
  }, [open, locked]);
  const choose = (name: View) => { dialog.current?.close(); navigate(name); };
  return <>
    <button className="view-finder-trigger" onClick={open} aria-label="Find a workspace view" aria-haspopup="dialog">
      <Search size={14}/><span>Find a view</span><kbd>Ctrl K</kbd>
    </button>
    <dialog className="view-finder" aria-label="Find a workspace view" ref={dialog} onClick={e => {
      if (e.target === dialog.current) {
        const bounds = dialog.current!.getBoundingClientRect();
        if (e.clientX < bounds.left || e.clientX > bounds.right || e.clientY < bounds.top || e.clientY > bounds.bottom) dialog.current?.close();
      }
    }}>
      <div className="finder-field"><Search size={19}/><input ref={input} type="search" value={query} autoComplete="off"
        placeholder="Find a workspace view…" role="combobox" aria-label="Search views" aria-expanded="true"
        aria-controls="finder-results" aria-activedescendant={matches[active] ? "destination-" + active : undefined}
        onChange={e => { setQuery(e.target.value); setActive(0); }}
        onKeyDown={e => {
          if (!matches.length) return;
          if (e.key === "Enter") { e.preventDefault(); choose(matches[active].name); }
          if (e.key === "ArrowDown" || e.key === "ArrowUp") {
            e.preventDefault(); const next = (active + (e.key === "ArrowDown" ? 1 : -1) + matches.length) % matches.length;
            setActive(next); document.getElementById("destination-" + next)?.scrollIntoView({block:"nearest"});
          }
        }}/>
        <button className="icon-button" onClick={() => dialog.current?.close()} aria-label="Close view search"><X size={16}/></button></div>
      <div className="finder-results" role="listbox" id="finder-results" aria-label="Matching views">
        {matches.map(({name,icon:Icon},i) => <button key={name} id={"destination-" + i} role="option" tabIndex={-1}
          aria-selected={i === active} onPointerMove={() => setActive(i)} onClick={() => choose(name)}>
          <Icon size={17}/><span>{name}</span>{name === view ? <Check size={14}/> : <ArrowRight size={14}/>}</button>)}
      </div>
      {!matches.length && <p className="finder-empty">No views match “{query}”.</p>}
      <footer><span>↑ ↓ Choose a view</span><span><ArrowDownLeft size={12}/> Enter to open</span></footer>
    </dialog>
  </>;
}

export function WorkspaceHeader({view, navigate, openMenu, sidebar, light, toggleTheme, ready, locked, guide}: {
  view: View; navigate: (v: View) => void; openMenu: () => void; sidebar: boolean;
  light: boolean; toggleTheme: () => void; ready: boolean; locked: boolean; guide: () => void;
}) {
  return <header className="topbar terminal-topbar"><div className="breadcrumb">
    <button id="workspace-menu" className="icon-button mobile-menu" onClick={openMenu} aria-label="Toggle navigation"
      aria-expanded={sidebar} aria-controls="workspace-navigation"><Menu size={19}/></button>
    <img className="mobile-brand" src="/aegis-logo.svg#wordmark" width="70" height="22" alt="AEGIS"/><Boxes className="breadcrumb-icon" size={14}/><span>Workspace</span><ChevronRight size={12}/><b>{view}</b>
  </div><div className="topbar-tools"><ViewFinder view={view} navigate={navigate} locked={locked}/>
    <span className={"connection" + (ready ? " ready" : "")}><i/>{ready ? "Local online" : "Connecting"}</span>
    <UtcClock/><button id="tour-launch" className="icon-button tour-launch" onClick={guide} aria-label="Open workspace guide" title="Workspace guide"><CircleHelp size={17}/></button><button className="icon-button theme-toggle" onClick={toggleTheme}
      aria-label={light ? "Switch to dark theme" : "Switch to light theme"}>{light ? <Moon size={16}/> : <Sun size={16}/>}</button>
  </div></header>;
}
