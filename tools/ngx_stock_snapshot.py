#!/usr/bin/env python3
"""Pull a research snapshot for one or more NGX stocks from the three master Excel files.

Usage:
    python3 tools/ngx_stock_snapshot.py MASTER_DIR SYMBOL [SYMBOL ...] [--date YYYY-MM-DD] [--json OUT.json]

MASTER_DIR holds ngx_valuation.xlsx, ngx_technical.xlsx and ngx_financials.xlsx
(the files the data-extract skill appends to every weekday).

For each symbol it prints, as of the latest date on or before --date:
  - valuation:  market cap, P/E, P/S, P/B, PEG, free cash flow yield, EV/EBITDA
  - financials: sales, EBITDA, net profit, cash from operations, FCF, EPS, cash, debt, equity, book value/share
  - price:      last price, 50/200-day averages, RSI, distance from 52-week high/low
  - history:    price change over 1 week, 1 month, 3 months and since the first date in the files
With several symbols it also prints a side-by-side comparison table.

Notes:
  - Columns that sit behind investing.com's "Upgrade to Pro+" paywall come through as 0 or text;
    they are reported as n/a, never as a real zero.
  - The screener's Buy/Sell signal columns (15 Minutes ... Monthly) are deliberately left out:
    public MoloneyStreetRe content never uses buy/sell language.
  - Read-only: the master files are never changed.
"""
import argparse
import datetime as dt
import json
import sys
from pathlib import Path

import openpyxl

FILES = {
    "valuation": "ngx_valuation.xlsx",
    "technical": "ngx_technical.xlsx",
    "financials": "ngx_financials.xlsx",
}
KEEP = {
    "valuation": ["Market Cap", "P/E Ratio", "Price to Sales", "Price to Book", "PEG Ratio",
                  "Free Cash Flow Yield", "EV to EBITDA"],
    "financials": ["Sales", "EBITDA", "Net Profit", "Cash from Operations", "Free Cash Flow", "EPS",
                   "Cash", "Total Debt", "Net Debt", "Total Equity", "Book Value / Share"],
    "technical": ["Last Trade Price", "50 Day Moving Avg", "200 Day Moving Avg", "RSI (14d)",
                  "Change from 52wk High", "Change from 52wk Low"],
}
PERCENT_COLS = {"Free Cash Flow Yield", "Change from 52wk High", "Change from 52wk Low"}
PERIODS = [("1 week", 7), ("1 month", 30), ("3 months", 91)]


def as_date(v):
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    if isinstance(v, str):
        for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
            try:
                return dt.datetime.strptime(v.strip(), fmt).date()
            except ValueError:
                pass
    return None


def to_number(v):
    """'₦779.70' -> 779.7, '16.9x' -> 16.9, '₦1.70T' -> 1.7e12. None if not a number."""
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).replace("₦", "").replace("NGN", "").replace(",", "").strip()
    mult = 1.0
    if s.endswith("x") or s.endswith("%"):
        s = s[:-1]
    for suf, m in (("T", 1e12), ("B", 1e9), ("M", 1e6), ("K", 1e3)):
        if s.endswith(suf):
            s, mult = s[:-1], m
            break
    try:
        return float(s) * mult
    except ValueError:
        return None


def show(col, v):
    if v is None or (isinstance(v, str) and "Upgrade" in v):
        return "n/a"
    if isinstance(v, str) and to_number(v) == 0:
        return "n/a"  # e.g. banks show "NGN 0" EBITDA: not reported, not a real zero
    if isinstance(v, (int, float)):
        if v == 0 and col not in ("RSI (14d)",):
            return "n/a"
        if col in PERCENT_COLS:
            return f"{v * 100:.1f}%" if abs(v) <= 5 else f"{v:.1f}%"
        return f"{v:,.2f}".rstrip("0").rstrip(".")
    return str(v)


def load(master_dir, symbols, cutoff):
    """Return {tab: {symbol: [(date, rowdict), ...sorted]}} for the wanted symbols."""
    out = {}
    for tab, fname in FILES.items():
        path = Path(master_dir) / fname
        if not path.exists():
            sys.exit(f"Missing {path}")
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        ws = wb.worksheets[0]
        rows = ws.iter_rows(values_only=True)
        headers = [str(h).strip() if h is not None else "" for h in next(rows)]
        i_date, i_sym = headers.index("Date"), headers.index("Symbol")
        found = {s: [] for s in symbols}
        for r in rows:
            sym = (r[i_sym] or "").strip() if isinstance(r[i_sym], str) else r[i_sym]
            if sym in found:
                d = as_date(r[i_date])
                if d and d <= cutoff:
                    found[sym].append((d, dict(zip(headers, r))))
        for s in found:
            found[s].sort(key=lambda x: x[0])
        out[tab] = found
        wb.close()
    return out


def price_on_or_before(hist, day):
    best = None
    for d, row in hist:
        if d <= day:
            best = (d, to_number(row.get("Last Trade Price")))
    return best


def snapshot(data, sym):
    tech = data["technical"][sym]
    if not tech and not data["valuation"][sym]:
        return None
    snap = {"symbol": sym, "name": None, "as_of": None, "valuation": {}, "financials": {},
            "price": {}, "history": {}}
    for tab in ("valuation", "financials", "technical"):
        hist = data[tab][sym]
        if not hist:
            continue
        d, row = hist[-1]
        snap["name"] = snap["name"] or row.get("Name")
        snap["as_of"] = max(filter(None, [snap["as_of"], d.isoformat()]))
        key = "price" if tab == "technical" else tab
        for col in KEEP[tab]:
            snap[key][col] = show(col, row.get(col))
    if tech:
        last_d, last_p = tech[-1][0], to_number(tech[-1][1].get("Last Trade Price"))
        periods = PERIODS + [("since " + tech[0][0].strftime("%d/%m/%Y"), (last_d - tech[0][0]).days)]
        for label, days in periods:
            past = price_on_or_before(tech, last_d - dt.timedelta(days=days))
            if past and past[1] and last_p:
                snap["history"][label] = (f"{(last_p / past[1] - 1) * 100:+.1f}% "
                                          f"(₦{past[1]:,.2f} on {past[0].strftime('%d/%m/%Y')})")
            else:
                snap["history"][label] = "n/a"
    return snap


def print_snap(s):
    print(f"\n## {s['name']} ({s['symbol']}), data as of {dt.date.fromisoformat(s['as_of']).strftime('%d/%m/%Y')}")
    for section in ("price", "history", "valuation", "financials"):
        print(f"\n**{section.title()}**")
        for k, v in s[section].items():
            print(f"- {k}: {v}")


def print_compare(snaps):
    cols = ["Last Trade Price", "Market Cap", "P/E Ratio", "Price to Book", "Free Cash Flow Yield",
            "Net Profit", "Total Debt"]
    print("\n## Comparison\n")
    print("| Symbol | " + " | ".join(cols) + " | 3 months |")
    print("|" + "---|" * (len(cols) + 2))
    for s in snaps:
        merged = {**s["valuation"], **s["financials"], **s["price"]}
        row = [merged.get(c, "n/a") for c in cols]
        print(f"| {s['symbol']} | " + " | ".join(row) + f" | {s['history'].get('3 months', 'n/a').split(' ')[0]} |")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("master_dir")
    ap.add_argument("symbols", nargs="+")
    ap.add_argument("--date", help="as-of date YYYY-MM-DD (default: latest in the files)")
    ap.add_argument("--json", help="also write the snapshot(s) to this JSON file")
    a = ap.parse_args()
    cutoff = dt.date.fromisoformat(a.date) if a.date else dt.date.max
    symbols = [s.upper() for s in a.symbols]
    data = load(a.master_dir, symbols, cutoff)
    snaps, missing = [], []
    for sym in symbols:
        s = snapshot(data, sym)
        (snaps.append(s) if s else missing.append(sym))
    for s in snaps:
        print_snap(s)
    if len(snaps) > 1:
        print_compare(snaps)
    if missing:
        print(f"\nNot found in the master files: {', '.join(missing)}", file=sys.stderr)
    if a.json:
        Path(a.json).write_text(json.dumps(snaps, indent=1, ensure_ascii=False))
    sys.exit(1 if not snaps else 0)


if __name__ == "__main__":
    main()
