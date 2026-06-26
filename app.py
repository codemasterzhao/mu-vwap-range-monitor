#!/usr/bin/env python3
import json
import math
import sys
import time as time_module
import urllib.parse
from copy import deepcopy
from dataclasses import dataclass, asdict
from datetime import datetime, time, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from zoneinfo import ZoneInfo

import certifi
import requests

PT = ZoneInfo("America/Los_Angeles")


HTML = r"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>VWAP Range Monitor</title>
  <script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
  <style>
    :root {
      --bg: #f7f8fb;
      --panel: #ffffff;
      --ink: #17202a;
      --muted: #64748b;
      --line: #d8dee9;
      --blue: #1f5fa8;
      --green: #0f8a4b;
      --red: #b4232a;
      --amber: #a15c00;
      --purple: #7442a8;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      background: var(--bg);
      color: var(--ink);
    }
    header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      padding: 14px 18px;
      background: var(--panel);
      border-bottom: 1px solid var(--line);
      position: sticky;
      top: 0;
      z-index: 5;
    }
    h1 { margin: 0; font-size: 18px; font-weight: 650; letter-spacing: 0; }
    .controls {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
      justify-content: flex-end;
    }
    input, select, button {
      height: 34px;
      border: 1px solid var(--line);
      background: #fff;
      color: var(--ink);
      border-radius: 6px;
      padding: 0 10px;
      font-size: 14px;
    }
    button {
      cursor: pointer;
      background: #10233f;
      color: #fff;
      border-color: #10233f;
    }
    main { padding: 14px 18px 18px; }
    .grid {
      display: grid;
      grid-template-columns: repeat(6, minmax(120px, 1fr));
      gap: 10px;
      margin-bottom: 12px;
    }
    .card {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 10px 12px;
      min-height: 74px;
    }
    .confirm-grid {
      display: grid;
      grid-template-columns: repeat(4, minmax(150px, 1fr));
      gap: 10px;
      margin-bottom: 12px;
    }
    .confirm-table td:nth-child(3) { font-weight: 700; }
    .pill-long { color: var(--green); }
    .pill-short { color: var(--red); }
    .pill-neutral { color: var(--amber); }
    .label {
      font-size: 12px;
      color: var(--muted);
      margin-bottom: 7px;
      white-space: nowrap;
    }
    .value {
      font-size: 20px;
      font-weight: 680;
      line-height: 1.2;
    }
    .sub {
      margin-top: 5px;
      font-size: 12px;
      color: var(--muted);
      line-height: 1.35;
    }
    .signal-long { color: var(--green); }
    .signal-short { color: var(--red); }
    .signal-wait { color: var(--amber); }
    .panel {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 8px;
    }
    .section-title {
      margin: 16px 0 10px;
      font-size: 14px;
      font-weight: 700;
      color: var(--ink);
    }
    .chart { width: 100%; min-height: 420px; }
    #chart { height: calc(100vh - 250px); min-height: 480px; }
    #contextChart, #dramChart { height: 430px; }
    .table-wrap {
      margin-top: 12px;
      overflow-x: auto;
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
    }
    table { border-collapse: collapse; width: 100%; font-size: 13px; }
    th, td { padding: 8px 10px; border-bottom: 1px solid var(--line); text-align: left; white-space: nowrap; }
    th { color: var(--muted); font-weight: 600; background: #fbfcfe; }
    tr:last-child td { border-bottom: 0; }
    .footnote {
      margin-top: 10px;
      color: var(--muted);
      font-size: 12px;
      line-height: 1.45;
    }
    @media (max-width: 980px) {
      header { align-items: flex-start; flex-direction: column; }
      .controls { justify-content: flex-start; }
      .grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .confirm-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      #chart, #contextChart, #dramChart { height: 520px; }
    }
  </style>
</head>
<body>
  <header>
    <h1>VWAP Dynamic Range Monitor</h1>
    <div class="controls">
      <input id="symbol" value="MU" aria-label="symbol" />
      <input id="contextSymbol" value="QQQ->NDX" aria-label="context symbol" />
      <input id="dramSymbol" value="DRAM" aria-label="dram symbol" />
      <select id="refresh">
        <option value="5">5s</option>
        <option value="10" selected>10s</option>
        <option value="20">20s</option>
        <option value="60">60s</option>
      </select>
      <button id="reload">Refresh</button>
    </div>
  </header>
  <main>
    <div class="section-title" id="primaryTitle">Primary</div>
    <section class="grid">
      <div class="card"><div class="label">Latest</div><div class="value" id="latest">-</div><div class="sub" id="latestSub">-</div></div>
      <div class="card"><div class="label">VWAP</div><div class="value" id="vwap">-</div><div class="sub" id="vwapSub">-</div></div>
      <div class="card"><div class="label">Dynamic Upper</div><div class="value" id="upper">-</div><div class="sub" id="upperSub">-</div></div>
      <div class="card"><div class="label">Dynamic Lower</div><div class="value" id="lower">-</div><div class="sub" id="lowerSub">-</div></div>
      <div class="card"><div class="label">Signal</div><div class="value" id="signal">-</div><div class="sub" id="signalSub">-</div></div>
      <div class="card"><div class="label">Position</div><div class="value" id="position">-</div><div class="sub" id="positionSub">-</div></div>
    </section>
    <section class="panel"><div id="chart" class="chart"></div></section>
    <section class="table-wrap">
      <table>
        <thead><tr><th>#</th><th>Signal</th><th>Dir</th><th>Entry</th><th>Exit</th><th>Reason</th><th>PnL</th></tr></thead>
        <tbody id="trades"></tbody>
      </table>
    </section>
    <div class="section-title" id="contextTitle">Market Confirmation</div>
    <section class="grid">
      <div class="card"><div class="label">Latest</div><div class="value" id="ctxLatest">-</div><div class="sub" id="ctxLatestSub">-</div></div>
      <div class="card"><div class="label">VWAP</div><div class="value" id="ctxVwap">-</div><div class="sub" id="ctxVwapSub">-</div></div>
      <div class="card"><div class="label">Dynamic Upper</div><div class="value" id="ctxUpper">-</div><div class="sub" id="ctxUpperSub">-</div></div>
      <div class="card"><div class="label">Dynamic Lower</div><div class="value" id="ctxLower">-</div><div class="sub" id="ctxLowerSub">-</div></div>
      <div class="card"><div class="label">Signal</div><div class="value" id="ctxSignal">-</div><div class="sub" id="ctxSignalSub">-</div></div>
      <div class="card"><div class="label">Position</div><div class="value" id="ctxPosition">-</div><div class="sub" id="ctxPositionSub">-</div></div>
    </section>
    <section class="panel"><div id="contextChart" class="chart"></div></section>
    <div class="section-title">NDX High-Win Confirmation Board</div>
    <section class="confirm-grid">
      <div class="card"><div class="label">Verdict</div><div class="value" id="confirmVerdict">-</div><div class="sub" id="confirmVerdictSub">-</div></div>
      <div class="card"><div class="label">Long Support</div><div class="value signal-long" id="confirmLong">-</div><div class="sub" id="confirmLongSub">-</div></div>
      <div class="card"><div class="label">Short Support</div><div class="value signal-short" id="confirmShort">-</div><div class="sub" id="confirmShortSub">-</div></div>
      <div class="card"><div class="label">Rule</div><div class="value" id="confirmRule">5 / 7</div><div class="sub">QQQ + SMH + at least 3 mega-cap names</div></div>
    </section>
    <section class="table-wrap">
      <table class="confirm-table">
        <thead><tr><th>Symbol</th><th>Role</th><th>Side</th><th>Last</th><th>VWAP</th><th>Dist</th><th>Open</th><th>Time</th></tr></thead>
        <tbody id="confirmationRows"></tbody>
      </table>
    </section>
    <section class="table-wrap">
      <table>
        <thead><tr><th>#</th><th>Signal</th><th>Dir</th><th>Entry</th><th>Exit</th><th>Reason</th><th>PnL</th></tr></thead>
        <tbody id="contextTrades"></tbody>
      </table>
    </section>
    <div class="section-title" id="dramTitle">DRAM Confirmation</div>
    <section class="grid">
      <div class="card"><div class="label">Latest</div><div class="value" id="dramLatest">-</div><div class="sub" id="dramLatestSub">-</div></div>
      <div class="card"><div class="label">VWAP</div><div class="value" id="dramVwap">-</div><div class="sub" id="dramVwapSub">-</div></div>
      <div class="card"><div class="label">Dynamic Upper</div><div class="value" id="dramUpper">-</div><div class="sub" id="dramUpperSub">-</div></div>
      <div class="card"><div class="label">Dynamic Lower</div><div class="value" id="dramLower">-</div><div class="sub" id="dramLowerSub">-</div></div>
      <div class="card"><div class="label">Signal</div><div class="value" id="dramSignal">-</div><div class="sub" id="dramSignalSub">-</div></div>
      <div class="card"><div class="label">Position</div><div class="value" id="dramPosition">-</div><div class="sub" id="dramPositionSub">-</div></div>
    </section>
    <section class="panel"><div id="dramChart" class="chart"></div></section>
    <section class="table-wrap">
      <table>
        <thead><tr><th>#</th><th>Signal</th><th>Dir</th><th>Entry</th><th>Exit</th><th>Reason</th><th>PnL</th></tr></thead>
        <tbody id="dramTrades"></tbody>
      </table>
    </section>
    <div class="footnote" id="status">Loading...</div>
  </main>
  <script>
    let timer = null;

    function fmt(n, digits=2) {
      if (n === null || n === undefined || Number.isNaN(n)) return "-";
      return Number(n).toFixed(digits);
    }

    function clsForSignal(kind) {
      if (kind === "LONG") return "signal-long";
      if (kind === "SHORT") return "signal-short";
      return "signal-wait";
    }

    function displaySymbol(symbol) {
      if (symbol === "QQQ->NDX") return "Nasdaq-100 Proxy";
      if (symbol === "^NDX" || symbol === "NDX") return "Nasdaq-100";
      if (symbol === "DRAM") return "DRAM ETF";
      return symbol;
    }

    async function fetchState(symbol) {
      const response = await fetch(`/api/state?symbol=${encodeURIComponent(symbol)}&max_trades=3&_=${Date.now()}`, {
        cache: "no-store"
      });
      const data = await response.json();
      if (data.error) throw new Error(data.error);
      return data;
    }

    async function fetchConfirmation() {
      const response = await fetch(`/api/confirmation?_=${Date.now()}`, { cache: "no-store" });
      const data = await response.json();
      if (data.error) throw new Error(data.error);
      return data;
    }

    function updateSummary(data, ids) {
      document.getElementById(ids.latest).textContent = fmt(data.latest.close);
      document.getElementById(ids.latestSub).textContent = `${data.latest.time_pt} PT`;
      document.getElementById(ids.vwap).textContent = fmt(data.latest.vwap);
      document.getElementById(ids.vwapSub).textContent = `dist ${fmt(data.latest.close - data.latest.vwap)} pts`;
      document.getElementById(ids.upper).textContent = fmt(data.range.upper);
      document.getElementById(ids.upperSub).textContent = `updates ${data.range.updates}`;
      document.getElementById(ids.lower).textContent = fmt(data.range.lower);
      document.getElementById(ids.lowerSub).textContent = `init ${fmt(data.range.initial_low)} / ${fmt(data.range.initial_high)}`;

      const signal = document.getElementById(ids.signal);
      signal.textContent = data.signal.action;
      signal.className = `value ${clsForSignal(data.signal.direction)}`;
      document.getElementById(ids.signalSub).textContent = data.signal.reason;

      const pos = document.getElementById(ids.position);
      if (data.open_trade) {
        pos.textContent = `${data.open_trade.dir.toUpperCase()} ${fmt(data.open_trade.entry)}`;
        pos.className = `value ${data.open_trade.dir === "long" ? "signal-long" : "signal-short"}`;
        document.getElementById(ids.positionSub).textContent = `stop ${data.open_trade.stop_label} ${fmt(data.open_trade.stop)} | target ${fmt(data.open_trade.target1)}`;
      } else {
        pos.textContent = "FLAT";
        pos.className = "value signal-wait";
        document.getElementById(ids.positionSub).textContent = `trades ${data.trades.length}/${data.config.max_trades}`;
      }
    }

    async function loadData() {
      const symbol = document.getElementById("symbol").value.trim().toUpperCase() || "MU";
      const contextSymbol = document.getElementById("contextSymbol").value.trim().toUpperCase() || "QQQ->NDX";
      const dramSymbol = document.getElementById("dramSymbol").value.trim().toUpperCase() || "DRAM";
      const [data, contextData, dramData, confirmationData] = await Promise.all([fetchState(symbol), fetchState(contextSymbol), fetchState(dramSymbol), fetchConfirmation()]);

      document.getElementById("primaryTitle").textContent = `${displaySymbol(data.symbol)} Primary`;
      document.getElementById("contextTitle").textContent = `${displaySymbol(contextData.symbol)} Market Confirmation`;
      document.getElementById("dramTitle").textContent = `${displaySymbol(dramData.symbol)} Confirmation`;
      updateSummary(data, {
        latest: "latest", latestSub: "latestSub", vwap: "vwap", vwapSub: "vwapSub",
        upper: "upper", upperSub: "upperSub", lower: "lower", lowerSub: "lowerSub",
        signal: "signal", signalSub: "signalSub", position: "position", positionSub: "positionSub"
      });
      updateSummary(contextData, {
        latest: "ctxLatest", latestSub: "ctxLatestSub", vwap: "ctxVwap", vwapSub: "ctxVwapSub",
        upper: "ctxUpper", upperSub: "ctxUpperSub", lower: "ctxLower", lowerSub: "ctxLowerSub",
        signal: "ctxSignal", signalSub: "ctxSignalSub", position: "ctxPosition", positionSub: "ctxPositionSub"
      });
      updateSummary(dramData, {
        latest: "dramLatest", latestSub: "dramLatestSub", vwap: "dramVwap", vwapSub: "dramVwapSub",
        upper: "dramUpper", upperSub: "dramUpperSub", lower: "dramLower", lowerSub: "dramLowerSub",
        signal: "dramSignal", signalSub: "dramSignalSub", position: "dramPosition", positionSub: "dramPositionSub"
      });

      renderChart(data, "chart");
      renderChart(contextData, "contextChart");
      renderChart(dramData, "dramChart");
      renderConfirmation(confirmationData);
      renderTrades(data.trades, "trades");
      renderTrades(contextData.trades, "contextTrades");
      renderTrades(dramData.trades, "dramTrades");
      document.getElementById("status").textContent =
        `${displaySymbol(data.symbol)} ${data.session_date} ${data.latest.time_pt} PT | ${displaySymbol(contextData.symbol)} ${contextData.session_date} ${contextData.latest.time_pt} PT | ${displaySymbol(dramData.symbol)} ${dramData.session_date} ${dramData.latest.time_pt} PT | source: Yahoo Finance 1m chart, minute-level and may be delayed | updated ${new Date().toLocaleTimeString()}`;
    }

    function sideClass(side) {
      if (side === "LONG") return "pill-long";
      if (side === "SHORT") return "pill-short";
      return "pill-neutral";
    }

    function renderConfirmation(data) {
      const verdict = document.getElementById("confirmVerdict");
      verdict.textContent = data.verdict.action;
      verdict.className = `value ${clsForSignal(data.verdict.direction)}`;
      document.getElementById("confirmVerdictSub").textContent = data.verdict.reason;
      document.getElementById("confirmLong").textContent = `${data.counts.long_total}/7`;
      document.getElementById("confirmLongSub").textContent = `QQQ ${data.counts.qqq_long ? "yes" : "no"} | SMH ${data.counts.smh_long ? "yes" : "no"} | mega ${data.counts.mega_long}/5`;
      document.getElementById("confirmShort").textContent = `${data.counts.short_total}/7`;
      document.getElementById("confirmShortSub").textContent = `QQQ ${data.counts.qqq_short ? "yes" : "no"} | SMH ${data.counts.smh_short ? "yes" : "no"} | mega ${data.counts.mega_short}/5`;

      const body = document.getElementById("confirmationRows");
      body.innerHTML = "";
      for (const row of data.rows) {
        const tr = document.createElement("tr");
        tr.innerHTML = `<td>${row.symbol}</td><td>${row.role}</td><td class="${sideClass(row.side)}">${row.side}</td><td>${fmt(row.last)}</td><td>${fmt(row.vwap)}</td><td>${fmt(row.dist_vwap_pct)}%</td><td>${fmt(row.from_open_pct)}%</td><td>${row.time_pt} PT</td>`;
        body.appendChild(tr);
      }
    }

    function renderChart(data, targetId) {
      const x = data.bars.map(b => b.time_pt);
      const candle = {
        type: "candlestick",
        x,
        open: data.bars.map(b => b.open),
        high: data.bars.map(b => b.high),
        low: data.bars.map(b => b.low),
        close: data.bars.map(b => b.close),
        name: data.symbol,
        increasing: { line: { color: "#0f8a4b" } },
        decreasing: { line: { color: "#b4232a" } }
      };
      const vwap = {
        type: "scatter",
        mode: "lines",
        x,
        y: data.bars.map(b => b.vwap),
        name: "VWAP",
        line: { color: "#1f5fa8", width: 2 }
      };
      const upper = {
        type: "scatter",
        mode: "lines",
        x,
        y: data.bars.map(() => data.range.upper),
        name: "Dynamic Upper",
        line: { color: "#7442a8", width: 1.5, dash: "dash" }
      };
      const lower = {
        type: "scatter",
        mode: "lines",
        x,
        y: data.bars.map(() => data.range.lower),
        name: "Dynamic Lower",
        line: { color: "#7442a8", width: 1.5, dash: "dash" }
      };
      const entryX = [];
      const entryY = [];
      const entryText = [];
      const exitX = [];
      const exitY = [];
      const exitText = [];
      for (const t of data.trades) {
        entryX.push(t.entry_time_pt);
        entryY.push(t.entry);
        entryText.push(`${t.signal} ${t.dir}`);
        if (t.exit_time_pt) {
          exitX.push(t.exit_time_pt);
          exitY.push(t.exit_price);
          exitText.push(`${t.exit_reason} ${fmt(t.pnl_points)}`);
        }
      }
      const entries = {
        type: "scatter",
        mode: "markers+text",
        x: entryX,
        y: entryY,
        text: entryText,
        textposition: "top center",
        name: "Entries",
        marker: { color: "#0f8a4b", size: 9, symbol: "triangle-up" }
      };
      const exits = {
        type: "scatter",
        mode: "markers",
        x: exitX,
        y: exitY,
        text: exitText,
        name: "Exits",
        marker: { color: "#111827", size: 9, symbol: "x" }
      };
      const layout = {
        margin: { l: 48, r: 18, t: 20, b: 32 },
        paper_bgcolor: "#ffffff",
        plot_bgcolor: "#ffffff",
        xaxis: { rangeslider: { visible: false }, showgrid: false },
        yaxis: { showgrid: true, gridcolor: "#edf1f7" },
        legend: { orientation: "h", x: 0, y: 1.08 },
        showlegend: true
      };
      Plotly.react(targetId, [candle, vwap, upper, lower, entries, exits], layout, {responsive: true, displayModeBar: true});
    }

    function renderTrades(trades, targetId) {
      const body = document.getElementById(targetId);
      body.innerHTML = "";
      for (const [i, t] of trades.entries()) {
        const row = document.createElement("tr");
        row.innerHTML = `<td>${i + 1}</td><td>${t.signal}</td><td>${t.dir}</td><td>${t.entry_time_pt} @ ${fmt(t.entry)}</td><td>${t.exit_time_pt || "-"} @ ${fmt(t.exit_price)}</td><td>${t.exit_reason || "-"}</td><td>${fmt(t.pnl_points)} pts / ${fmt(t.pnl_pct)}%</td>`;
        body.appendChild(row);
      }
    }

    function schedule() {
      if (timer) clearInterval(timer);
      const sec = Number(document.getElementById("refresh").value);
      timer = setInterval(() => loadData().catch(err => {
        document.getElementById("status").textContent = err.message;
      }), sec * 1000);
    }

    document.getElementById("reload").addEventListener("click", () => loadData().catch(err => document.getElementById("status").textContent = err.message));
    document.getElementById("refresh").addEventListener("change", schedule);
    document.getElementById("symbol").addEventListener("change", () => loadData().catch(err => document.getElementById("status").textContent = err.message));
    document.getElementById("contextSymbol").addEventListener("change", () => loadData().catch(err => document.getElementById("status").textContent = err.message));
    document.getElementById("dramSymbol").addEventListener("change", () => loadData().catch(err => document.getElementById("status").textContent = err.message));
    loadData().catch(err => document.getElementById("status").textContent = err.message);
    schedule();
  </script>
</body>
</html>
"""


@dataclass
class Trade:
    signal: str
    dir: str
    entry_time_pt: str
    entry: float
    exit_time_pt: str | None = None
    exit_price: float | None = None
    exit_reason: str | None = None
    pnl_points: float = 0.0
    pnl_pct: float = 0.0


def yahoo_chart(symbol: str) -> dict:
    url = (
        "https://query1.finance.yahoo.com/v8/finance/chart/"
        + urllib.parse.quote(symbol)
        + "?range=5d&interval=1m&includePrePost=false&_="
        + str(int(time_module.time()))
    )
    response = requests.get(
        url,
        headers={
            "User-Agent": "Mozilla/5.0",
            "Cache-Control": "no-cache",
            "Pragma": "no-cache",
        },
        timeout=15,
        verify=certifi.where(),
    )
    response.raise_for_status()
    data = response.json()
    err = data.get("chart", {}).get("error")
    if err:
        raise RuntimeError(str(err))
    return data["chart"]["result"][0]


def bars_from_chart(result: dict) -> tuple[str, list[dict]]:
    timestamps = result.get("timestamp") or []
    quote = result["indicators"]["quote"][0]
    rows = []
    for i, ts in enumerate(timestamps):
        dt = datetime.fromtimestamp(ts, PT)
        vals = {k: quote.get(k, [None] * len(timestamps))[i] for k in ("open", "high", "low", "close", "volume")}
        if any(vals[k] is None for k in ("open", "high", "low", "close")):
            continue
        if not (time(6, 30) <= dt.time() < time(13, 1)):
            continue
        rows.append(
            {
                "dt": dt,
                "date": dt.date().isoformat(),
                "time_pt": dt.strftime("%H:%M"),
                "open": float(vals["open"]),
                "high": float(vals["high"]),
                "low": float(vals["low"]),
                "close": float(vals["close"]),
                "volume": float(vals.get("volume") or 0),
            }
        )
    if not rows:
        raise RuntimeError("No regular-session 1m bars returned.")
    latest_date = rows[-1]["date"]
    rows = [r for r in rows if r["date"] == latest_date]
    add_vwap(rows)
    return latest_date, rows


def add_vwap(rows: list[dict]) -> None:
    num = 0.0
    den = 0.0
    close_sum = 0.0
    for i, r in enumerate(rows, start=1):
        typical = (r["high"] + r["low"] + r["close"]) / 3.0
        vol = r["volume"]
        num += typical * vol
        den += vol
        close_sum += r["close"]
        r["vwap"] = num / den if den > 0 else close_sum / i


def sign_vs_vwap(row: dict, tol_pct: float = 0.0) -> int:
    diff = (row["close"] - row["vwap"]) / row["vwap"] * 100.0
    if diff > tol_pct:
        return 1
    if diff < -tol_pct:
        return -1
    return 0


def clean_prior_side(rows: list[dict], idx: int, minutes: int = 30) -> int | None:
    if idx < minutes:
        return None
    window = rows[idx - minutes : idx]
    sides = [sign_vs_vwap(r) for r in window]
    if 0 in sides:
        sides = [s for s in sides if s != 0]
    if len(sides) < minutes - 2:
        return None
    if all(s == sides[0] for s in sides):
        return sides[0]
    return None


def five_min_indices(rows: list[dict]) -> list[int]:
    out = []
    for i, r in enumerate(rows):
        minute = r["dt"].minute
        if minute % 5 == 0 and r["dt"].time() > time(7, 0):
            out.append(i)
    return out


def is_nasdaq_100(symbol: str) -> bool:
    sym = symbol.upper()
    return sym in {"^NDX", "NDX"} or sym.startswith("NQ") or sym.startswith("MNQ")


def target_points(symbol: str, entry: float) -> tuple[float, float, bool]:
    sym = symbol.upper()
    if sym == "MU":
        return 10.0, 20.0, True
    if sym == "DRAM":
        return entry * 0.0075, entry * 0.015, False
    if is_nasdaq_100(symbol):
        return entry * 0.002, entry * 0.004, False
    return 1.5, 3.0, False


def manage_trade(
    rows: list[dict],
    entry_idx: int,
    direction: str,
    entry: float,
    signal: str,
    upper: float,
    lower: float,
    symbol: str,
) -> tuple[int | None, str | None, float | None, float, float]:
    range_t1, range_t2, flip_all_out = target_points(symbol, entry)
    flip_t1, flip_t2 = range_t1, range_t2

    t1, t2 = (flip_t1, flip_t2) if signal == "vwap_flip" else (range_t1, range_t2)
    rem = 1.0
    pnl = 0.0
    hit1 = False
    hit2 = False

    for j in range(entry_idx + 1, len(rows)):
        r = rows[j]
        high, low, vwap = r["high"], r["low"], r["vwap"]
        if signal == "range_break":
            if direction == "long" and low <= upper:
                px = upper
                pnl += rem * (px - entry)
                return j, "back_into_range", px, pnl, pnl / entry * 100.0
            if direction == "short" and high >= lower:
                px = lower
                pnl += rem * (entry - px)
                return j, "back_into_range", px, pnl, pnl / entry * 100.0

        if direction == "long":
            if low <= vwap:
                px = vwap
                pnl += rem * (px - entry)
                return j, "vwap_exit", px, pnl, pnl / entry * 100.0
            if signal == "vwap_flip" and flip_all_out and high >= entry + t1:
                px = entry + t1
                pnl += rem * (px - entry)
                return j, "tp_all", px, pnl, pnl / entry * 100.0
            if not hit1 and high >= entry + t1:
                pnl += 0.4 * t1
                rem -= 0.4
                hit1 = True
            if not hit2 and high >= entry + t2:
                pnl += 0.4 * t2
                rem -= 0.4
                hit2 = True
            if hit2 and rem > 0 and low <= entry + t1:
                pnl += rem * t1
                return j, "runner_back_tp1", entry + t1, pnl, pnl / entry * 100.0
        else:
            if high >= vwap:
                px = vwap
                pnl += rem * (entry - px)
                return j, "vwap_exit", px, pnl, pnl / entry * 100.0
            if signal == "vwap_flip" and flip_all_out and low <= entry - t1:
                px = entry - t1
                pnl += rem * (entry - px)
                return j, "tp_all", px, pnl, pnl / entry * 100.0
            if not hit1 and low <= entry - t1:
                pnl += 0.4 * t1
                rem -= 0.4
                hit1 = True
            if not hit2 and low <= entry - t2:
                pnl += 0.4 * t2
                rem -= 0.4
                hit2 = True
            if hit2 and rem > 0 and high >= entry - t1:
                pnl += rem * t1
                return j, "runner_back_tp1", entry - t1, pnl, pnl / entry * 100.0
    return None, None, None, 0.0, 0.0


def replay_strategy(rows: list[dict], symbol: str, max_trades: int) -> dict:
    if len(rows) < 31:
        return {
            "trades": [],
            "range": {"upper": None, "lower": None, "initial_high": None, "initial_low": None, "updates": 0},
            "open_trade": None,
            "signal": {"action": "WAIT", "direction": "WAIT", "reason": "Need first 30 minutes of bars."},
        }

    init = rows[:30]
    upper = max(r["high"] for r in init)
    lower = min(r["low"] for r in init)
    initial_high, initial_low = upper, lower
    updates = 0
    range_anchor_idx = 0
    next_idx = 30
    trades: list[Trade] = []
    open_trade = None

    for idx in five_min_indices(rows):
        if idx < next_idx or len(trades) >= max_trades:
            continue
        r = rows[idx]
        candidates = []
        if r["close"] > upper:
            candidates.append(("range_break", "long"))
        elif r["close"] < lower:
            candidates.append(("range_break", "short"))

        prior = clean_prior_side(rows, idx, 30)
        current_side = sign_vs_vwap(r)
        if prior is not None and current_side != 0 and current_side != prior:
            candidates.append(("vwap_flip", "long" if prior < 0 else "short"))

        if not candidates:
            continue
        dirs = {c[1] for c in candidates}
        if len(dirs) > 1:
            continue
        signal, direction = candidates[0]
        if len(candidates) > 1:
            signal = "range_vwap_confluence"
        entry = r["close"]
        trade = Trade(signal=signal, dir=direction, entry_time_pt=r["time_pt"], entry=entry)
        exit_idx, reason, exit_price, pnl, pct = manage_trade(
            rows, idx, direction, entry, "range_break" if signal == "range_vwap_confluence" else signal, upper, lower, symbol
        )
        if exit_idx is None:
            latest = rows[-1]
            stop = upper if signal.startswith("range") and direction == "long" else lower if signal.startswith("range") else latest["vwap"]
            first_target, _, _ = target_points(symbol, entry)
            target = entry + first_target if direction == "long" else entry - first_target
            open_trade = {
                "signal": signal,
                "dir": direction,
                "entry_time_pt": r["time_pt"],
                "entry": entry,
                "stop": stop,
                "stop_label": "range" if signal.startswith("range") else "VWAP",
                "target1": target,
            }
            trades.append(trade)
            break

        er = rows[exit_idx]
        trade.exit_time_pt = er["time_pt"]
        trade.exit_reason = reason
        trade.exit_price = exit_price
        trade.pnl_points = pnl
        trade.pnl_pct = pct
        trades.append(trade)
        next_idx = exit_idx + 1

        if signal in ("range_break", "range_vwap_confluence"):
            segment = rows[range_anchor_idx : exit_idx + 1]
            upper = max(x["high"] for x in segment)
            lower = min(x["low"] for x in segment)
            updates += 1

    signal = next_signal(rows, upper, lower, len(trades), max_trades)
    return {
        "trades": [asdict(t) for t in trades],
        "range": {"upper": upper, "lower": lower, "initial_high": initial_high, "initial_low": initial_low, "updates": updates},
        "open_trade": open_trade,
        "signal": signal,
    }


def next_signal(rows: list[dict], upper: float, lower: float, trade_count: int, max_trades: int) -> dict:
    latest = rows[-1]
    if trade_count >= max_trades:
        return {"action": "WAIT", "direction": "WAIT", "reason": "Daily trade limit reached."}
    if latest["close"] > upper:
        return {"action": "CALL WATCH", "direction": "LONG", "reason": "Latest price is above dynamic upper."}
    if latest["close"] < lower:
        return {"action": "PUT WATCH", "direction": "SHORT", "reason": "Latest price is below dynamic lower."}
    prior = clean_prior_side(rows, len(rows) - 1, 30)
    side = sign_vs_vwap(latest)
    if prior is not None and side != 0 and side != prior:
        if side > 0:
            return {"action": "CALL WATCH", "direction": "LONG", "reason": "Rolling 30m clean VWAP flip up."}
        return {"action": "PUT WATCH", "direction": "SHORT", "reason": "Rolling 30m clean VWAP flip down."}
    return {"action": "WAIT", "direction": "WAIT", "reason": "Inside dynamic range or no clean VWAP flip."}


def single_state(symbol: str, max_trades: int) -> dict:
    result = yahoo_chart(symbol)
    session_date, rows = bars_from_chart(result)
    strategy = replay_strategy(rows, symbol, max_trades)
    latest = rows[-1]
    return {
        "symbol": symbol.upper(),
        "session_date": session_date,
        "latest": {"time_pt": latest["time_pt"], "close": latest["close"], "vwap": latest["vwap"]},
        "bars": [{k: r[k] for k in ("time_pt", "open", "high", "low", "close", "vwap")} for r in rows],
        "config": {"max_trades": max_trades},
        **strategy,
    }


def qqq_to_ndx_state(max_trades: int) -> dict:
    base = single_state("QQQ", max_trades)
    ndx_result = yahoo_chart("^NDX")
    ndx_session_date, ndx_rows = bars_from_chart(ndx_result)
    ndx_latest = ndx_rows[-1]
    ratio = ndx_latest["close"] / base["latest"]["close"]

    def scaled(value):
        return None if value is None else value * ratio

    payload = deepcopy(base)
    payload["symbol"] = "QQQ->NDX"
    payload["latest"] = {k: scaled(v) if k in ("close", "vwap") else v for k, v in payload["latest"].items()}
    for bar in payload["bars"]:
        for key in ("open", "high", "low", "close", "vwap"):
            bar[key] = scaled(bar[key])
    for key in ("upper", "lower", "initial_high", "initial_low"):
        payload["range"][key] = scaled(payload["range"][key])
    for trade in payload["trades"]:
        for key in ("entry", "exit_price", "pnl_points"):
            trade[key] = scaled(trade[key])
    if payload["open_trade"]:
        for key in ("entry", "stop", "target1"):
            payload["open_trade"][key] = scaled(payload["open_trade"][key])
    payload["config"]["proxy"] = {
        "source_symbol": "QQQ",
        "scale_symbol": "^NDX",
        "scale_ratio": ratio,
        "source_latest": base["latest"]["close"],
        "scale_latest": ndx_latest["close"],
        "scale_session_date": ndx_session_date,
        "scale_time_pt": ndx_latest["time_pt"],
        "note": "Signals use QQQ VWAP and QQQ dynamic range; prices are displayed in NDX-equivalent points.",
    }
    payload["signal"]["reason"] = "QQQ VWAP proxy. " + payload["signal"]["reason"]
    return payload


CONFIRMATION_SYMBOLS = (
    ("QQQ", "index proxy"),
    ("SMH", "semiconductor"),
    ("NVDA", "mega-cap"),
    ("MSFT", "mega-cap"),
    ("AAPL", "mega-cap"),
    ("AMZN", "mega-cap"),
    ("META", "mega-cap"),
)


def confirmation_side(row: dict, tol_pct: float = 0.03) -> str:
    diff = (row["close"] / row["vwap"] - 1.0) * 100.0
    if diff > tol_pct:
        return "LONG"
    if diff < -tol_pct:
        return "SHORT"
    return "NEUTRAL"


def confirmation_board() -> dict:
    rows = []
    session_date = None
    for symbol, role in CONFIRMATION_SYMBOLS:
        result = yahoo_chart(symbol)
        current_date, bars = bars_from_chart(result)
        latest = bars[-1]
        session_date = session_date or current_date
        dist = (latest["close"] / latest["vwap"] - 1.0) * 100.0
        rows.append(
            {
                "symbol": symbol,
                "role": role,
                "side": confirmation_side(latest),
                "last": latest["close"],
                "vwap": latest["vwap"],
                "dist_vwap_pct": dist,
                "from_open_pct": (latest["close"] / bars[0]["open"] - 1.0) * 100.0,
                "time_pt": latest["time_pt"],
                "session_date": current_date,
            }
        )

    lookup = {row["symbol"]: row for row in rows}
    mega_rows = [row for row in rows if row["role"] == "mega-cap"]
    long_total = sum(1 for row in rows if row["side"] == "LONG")
    short_total = sum(1 for row in rows if row["side"] == "SHORT")
    mega_long = sum(1 for row in mega_rows if row["side"] == "LONG")
    mega_short = sum(1 for row in mega_rows if row["side"] == "SHORT")
    qqq_long = lookup["QQQ"]["side"] == "LONG"
    qqq_short = lookup["QQQ"]["side"] == "SHORT"
    smh_long = lookup["SMH"]["side"] == "LONG"
    smh_short = lookup["SMH"]["side"] == "SHORT"

    long_pass = qqq_long and smh_long and mega_long >= 3 and long_total >= 5
    short_pass = qqq_short and smh_short and mega_short >= 3 and short_total >= 5
    if long_pass and not short_pass:
        verdict = {
            "action": "LONG SUPPORT",
            "direction": "LONG",
            "reason": "Confirmation board supports long setups. Wait for breakout, first pullback hold, then continuation.",
        }
    elif short_pass and not long_pass:
        verdict = {
            "action": "SHORT SUPPORT",
            "direction": "SHORT",
            "reason": "Confirmation board supports short setups. Wait for breakdown, first pullback failure, then continuation.",
        }
    else:
        verdict = {
            "action": "NO CONSENSUS",
            "direction": "WAIT",
            "reason": "Need QQQ and SMH aligned plus at least 3 of 5 mega-cap names.",
        }

    return {
        "session_date": session_date,
        "rows": rows,
        "counts": {
            "long_total": long_total,
            "short_total": short_total,
            "mega_long": mega_long,
            "mega_short": mega_short,
            "qqq_long": qqq_long,
            "qqq_short": qqq_short,
            "smh_long": smh_long,
            "smh_short": smh_short,
            "long_pass": long_pass,
            "short_pass": short_pass,
        },
        "verdict": verdict,
        "rule": "Strict: QQQ aligned, SMH aligned, at least 3/5 mega-cap names aligned, and total support at least 5/7. Board is only a filter; entry still requires first pullback confirmation.",
    }


def state(symbol: str, max_trades: int) -> dict:
    normalized = symbol.upper().replace(" ", "")
    if normalized in {"QQQ->NDX", "QQQ-NDX", "QQQ2NDX", "QQQTONDX", "QQQ_TO_NDX"}:
        return qqq_to_ndx_state(max_trades)
    return single_state(symbol, max_trades)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/":
            self.write(200, "text/html; charset=utf-8", HTML.encode())
            return
        if parsed.path == "/api/state":
            params = urllib.parse.parse_qs(parsed.query)
            symbol = (params.get("symbol", ["MU"])[0] or "MU").upper()
            max_trades = int(params.get("max_trades", ["3"])[0])
            try:
                payload = state(symbol, max_trades)
                self.write(200, "application/json", json.dumps(payload, allow_nan=False).encode())
            except Exception as exc:
                self.write(500, "application/json", json.dumps({"error": str(exc)}).encode())
            return
        if parsed.path == "/api/confirmation":
            try:
                payload = confirmation_board()
                self.write(200, "application/json", json.dumps(payload, allow_nan=False).encode())
            except Exception as exc:
                self.write(500, "application/json", json.dumps({"error": str(exc)}).encode())
            return
        self.write(404, "text/plain", b"not found")

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def write(self, code: int, content_type: str, body: bytes):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Serving http://127.0.0.1:{port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
