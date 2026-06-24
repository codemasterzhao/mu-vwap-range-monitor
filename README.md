# VWAP Dynamic Range Monitor

A small local web app for intraday VWAP/range monitoring.

The default setup is:

- Primary symbol: `MU`
- Market confirmation: `QQQ->NDX`
- Memory sector confirmation: `DRAM` / Roundhill Memory ETF
- Signals and VWAP for the confirmation pane use QQQ's tradable ETF data.
- Displayed confirmation prices are mapped into Nasdaq-100 points using the current `^NDX / QQQ` ratio.

## Features

- Pulls 1-minute Yahoo Finance chart data.
- Computes same-day VWAP.
- Tracks the first 30-minute range and dynamic range updates.
- Shows `CALL WATCH`, `PUT WATCH`, or `WAIT` based on the configured strategy logic.
- Shows simulated entries/exits and current open trade state.
- Displays a candlestick chart with VWAP, dynamic upper/lower levels, and trade markers.

## Strategy Defaults

Primary `MU`:

- Range target 1: `+10` points
- Range target 2: `+20` points
- VWAP flip: `+10` points all out

QQQ:

- Target 1: `+1.5` points
- Target 2: `+3.0` points

`QQQ->NDX` proxy:

- Signals use QQQ.
- Points are scaled by `NDX / QQQ`.
- Example: if the ratio is `41`, QQQ `+1.5` maps to roughly NDX `+61.5`.

DRAM ETF:

- Target 1: `+0.75%`
- Target 2: `+1.50%`

## Install

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
python app.py 8765
```

Then open:

```text
http://127.0.0.1:8765
```

## Data Notes

This app uses Yahoo Finance chart data. It is minute-level data and may be delayed, cached, incomplete, or temporarily rate limited. It is not exchange-grade real-time market data.

The app is for monitoring and research only. It does not place orders and should not be treated as financial advice.
