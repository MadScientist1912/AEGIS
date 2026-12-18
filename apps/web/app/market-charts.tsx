"use client";

import { useState } from "react";
import { PriceResearch } from "./price-research";

const markets = {
  Stocks: { symbol: "NASDAQ:AAPL", note: "Choose an exchange-qualified stock. Exchange coverage and delays vary." },
  Futures: { symbol: "CME_MINI:ES1!", note: "Continuous futures are reference charts. Select a dated contract for contract-specific research." },
  Options: { symbol: "", note: "Enter the exact exchange-qualified options contract. Availability must be confirmed with TradingView; an underlying stock chart is not an options quote." },
  Crypto: { symbol: "COINBASE:BTCUSD", note: "Prices belong to the selected exchange and pair." },
  Forex: { symbol: "FX:EURUSD", note: "Forex quotes reflect the selected provider, rather than a consolidated exchange price." },
};
type Market = keyof typeof markets;
const regions = {
  "North America": [["US · Apple", "NASDAQ:AAPL"], ["Canada · Royal Bank", "TSX:RY"]],
  "India": [["NSE · Reliance", "NSE:RELIANCE"], ["BSE · Reliance", "BSE:RELIANCE"]],
  "Europe": [["UK · Shell", "LSE:SHEL"], ["Germany · SAP", "XETR:SAP"], ["France · LVMH", "EURONEXT:MC"]],
  "Asia Pacific": [["Japan · Toyota", "TSE:7203"], ["Hong Kong · Tencent", "HKEX:700"], ["Australia · BHP", "ASX:BHP"]],
  "Middle East / Africa": [["Saudi Arabia · Aramco", "TADAWUL:2222"], ["South Africa · Naspers", "JSE:NPN"]],
  "Latin America": [["Brazil · Petrobras", "BMFBOVESPA:PETR4"], ["Mexico · América Móvil", "BMV:AMXB"]],
};

export function MarketCharts({ light }: { light: boolean }) {
  const [chartMode, setChartMode] = useState("AEGIS forecasts & signals");
  const [market, setMarket] = useState<Market>("Stocks");
  const [symbol, setSymbol] = useState("NASDAQ:AAPL");
  const [draft, setDraft] = useState("NASDAQ:AAPL");
  const [interval, setInterval] = useState("D");
  const [error, setError] = useState("");
  const [generation, setGeneration] = useState(0);
  const [region, setRegion] = useState<keyof typeof regions>("North America");
  const settings = { autosize: true, symbol, interval, timezone: "Etc/UTC", theme: light ? "light" : "dark",
    style: "1", locale: "en", allow_symbol_change: true, withdateranges: true, hide_side_toolbar: false,
    calendar: false, support_host: "https://www.tradingview.com" };
  // Cross-origin iframe used by TradingView's public advanced-chart embedding bootstrap.
  // Vendor JavaScript never executes in the authenticated AEGIS document. No price extraction or message bridge.
  const src = "https://www.tradingview-widget.com/embed-widget/advanced-chart/?locale=en&symbol=" +
    encodeURIComponent(symbol) + "#" + encodeURIComponent(JSON.stringify(settings));

  return <div className="market-workspace">
    <div className="market-tabs" aria-label="Chart workspace">{["AEGIS forecasts & signals", "TradingView charts"].map(mode=><button key={mode} className={chartMode===mode?"button primary":"button secondary"} aria-pressed={chartMode===mode} onClick={()=>setChartMode(mode)}>{mode}</button>)}</div>
    {chartMode==="AEGIS forecasts & signals"?<PriceResearch light={light}/>:<>
    <section className="panel">
      <div className="panel-heading"><h2>Market charts</h2><span className="tag blue">TRADINGVIEW · EXTERNAL DISPLAY</span></div>
      <div className="market-controls"><label>Global region<select value={region} onChange={e => setRegion(e.target.value as keyof typeof regions)}>{Object.keys(regions).map(r => <option key={r}>{r}</option>)}</select></label>
        <label>Stock examples<select aria-label="Regional stock example" value="" onChange={e => { if (e.target.value) {setMarket("Stocks");setDraft(e.target.value);setSymbol(e.target.value);setError("");} }}><option value="">Choose an example…</option>{regions[region].map(([label,value]) => <option key={value} value={value}>{label}</option>)}</select></label></div>
      <p className="market-note">Global scope · Free TradingView widgets. Examples are symbol shortcuts, not verified exchange coverage. <a href="https://www.tradingview.com/widget-docs/markets/" target="_blank" rel="noopener noreferrer">Check available markets ↗</a></p>
      <div className="market-tabs" aria-label="Asset class">{(Object.keys(markets) as Market[]).map(name =>
        <button className={market === name ? "button primary" : "button secondary"} aria-pressed={market === name} key={name}
          onClick={() => { setMarket(name); setDraft(markets[name].symbol); setSymbol(markets[name].symbol); setError(""); }}>{name}</button>)}</div>
      <form className="market-controls" onSubmit={e => { e.preventDefault(); const value = draft.trim().toUpperCase();
        if (!/^[A-Z0-9_]{1,30}:[A-Z0-9_.!\/\-]{1,100}$/.test(value)) { setError("Enter an exchange-qualified symbol, for example NASDAQ:AAPL or FX:EURUSD."); return; }
        setSymbol(value); setDraft(value); setError(""); setGeneration(n => n + 1);
      }}>
        <label>TradingView symbol<input value={draft} placeholder={market === "Options" ? "EXCHANGE:EXACT_CONTRACT" : "NASDAQ:AAPL"}
          maxLength={131} onChange={e => setDraft(e.target.value)} autoComplete="off" spellCheck={false}/></label>
        <label>Interval<select value={interval} onChange={e => setInterval(e.target.value)}>
          <option value="1">1 minute</option><option value="5">5 minutes</option><option value="15">15 minutes</option>
          <option value="60">1 hour</option><option value="D">1 day</option><option value="W">1 week</option></select></label>
        <button className="button primary" type="submit">Load chart</button>
      </form>
      {error && <p className="market-note" role="alert">{error}</p>}
      <p className="market-note">{markets[market].note}</p>
      {symbol ? <iframe key={`${symbol}-${interval}-${light}-${generation}`} className="market-frame" src={src}
        title={`TradingView ${symbol} market chart`} referrerPolicy="no-referrer"
        sandbox="allow-scripts allow-same-origin allow-popups allow-popups-to-escape-sandbox" allowFullScreen/>
        : <div className="market-empty"><h3>Select an options contract</h3><p>Enter the full TradingView symbol above. NSE/BSE and other derivatives coverage has not yet been verified.</p></div>}
      <div className="market-attribution"><a href="https://www.tradingview.com/" target="_blank" rel="noopener noreferrer">Track all markets on TradingView</a>
        <button className="text-button" onClick={() => setGeneration(n => n + 1)}>Reload chart</button>
        {symbol && <a href={`https://www.tradingview.com/chart/?symbol=${encodeURIComponent(symbol)}`} target="_blank" rel="noopener noreferrer">Open on TradingView ↗</a>}</div>
    </section>
    <div className="market-notices"><section className="panel"><h3>Check the chart’s data status</h3><p>Availability, session state and real-time or delayed status come from TradingView. Loading a chart does not verify a live price. If the embed is unavailable, reload or open it on TradingView.</p><p>The chart connects your browser to TradingView, which receives connection metadata. Your AEGIS session and stored research are not passed to the chart.</p></section>
      <section className="panel"><h3>Commercial setup pending</h3><p>This local preview uses the free public widget. Hosted multi-user sign-in and workspace isolation remain to be implemented. Free access does not guarantee all exchanges, live prices or derivatives availability.</p><p>The execution engine uses its own independently entitled data source. Chart prices and TradingView alerts are not ingested into AEGIS strategies.</p></section></div>
    </>}
  </div>;
}
