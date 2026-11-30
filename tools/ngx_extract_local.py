#!/usr/bin/env python3
"""Hands-free NGX data extract, run on Yinka's computer by Task Scheduler.

Opens the investing.com stock screener in Yinka's own Google Chrome (a separate profile kept just
for this, so their normal browsing isn't touched), sets the country to Nigeria, reads the
Valuation, Technical and Financials tables page by page, and appends today's rows to the three
master files with tools/ngx_extract_append.py. No file is downloaded, so there is no Save dialog.

Why real Chrome: investing.com sits behind Cloudflare. A Playwright-launched browser (headless or
not) is stopped by the "Just a moment..." check (the office-PC download failed every day from
2 Nov 2026). An ordinary Chrome window that Playwright only attaches to over the DevTools port
goes straight through (tested 30 Nov 2026).

Usage (Windows):
    python tools\\ngx_extract_local.py                 # run if due (see below)
    python tools\\ngx_extract_local.py --now           # run now, whatever the time
    python tools\\ngx_extract_local.py --now --dry-run # read the site and check, write nothing

When it runs on its own: weekdays from 17:00 London time (18:00 in Lagos, an hour before the
server's 19:00 WAT Nightly Refresh). Task Scheduler starts it every 10 minutes from 17:00 to
21:30; each start exits at once if today is already done, or after MAX_TRIES attempts. A file
called run_extract.request in the _extract folder starts a run at the next tick at any time on a
weekday, which is how a phone request reaches it.

Everything it does is written to <master dir>/_extract/: the capture (YYYY-MM-DD.json), a log,
and status.json / YYYY-MM-DD-summary.txt for the evening's summary.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import socket
import subprocess
import sys
import time
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ngx_extract_append as appender  # noqa: E402

MASTER_DIR = Path(r"C:\Users\odbal\MoloneyStreetRe\data\ngx")
CHROME = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
PROFILE = Path(os.path.expandvars(r"%LOCALAPPDATA%\MoloneyStreetRe\chrome-extract"))
PORT = 9333
URL = "https://uk.investing.com/stock-screener"
TABS = [("valuation", "Valuation"), ("technical", "Technical"), ("financials", "Financials")]
START_AT = dt.time(17, 0)     # London time
MAX_TRIES = 4                 # per day; many quick retries make Cloudflare's guard stricter
MIN_STOCKS = 120              # a full NGX screener day is ~141-143

OUT = MASTER_DIR / "_extract"
LOG_LINES: list[str] = []


def log(msg: str) -> None:
    line = f"{dt.datetime.now():%H:%M:%S} {msg}"
    LOG_LINES.append(line)
    print(line, flush=True)


# ── status file ──────────────────────────────────────────────────────────────

def read_status() -> dict:
    try:
        return json.loads((OUT / "status.json").read_text(encoding="utf-8"))
    except Exception:
        return {}


def write_status(st: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    st["updated"] = dt.datetime.now().isoformat(timespec="seconds")
    (OUT / "status.json").write_text(json.dumps(st, indent=2), encoding="utf-8")


def due(now: dt.datetime, force: bool) -> tuple[bool, str]:
    request = OUT / "run_extract.request"
    if force:
        return True, "run asked for with --now"
    if now.weekday() >= 5:
        return False, "weekend"
    st = read_status()
    today = now.date().isoformat()
    if request.exists():
        return True, "run requested (run_extract.request)"
    if st.get("date") == today and st.get("state") in ("done", "stopped"):
        return False, f"today already {st['state']}"
    if now.time() < START_AT:
        return False, f"before {START_AT:%H:%M}"
    if st.get("date") == today and st.get("tries", 0) >= MAX_TRIES:
        return False, f"{MAX_TRIES} tries already today"
    return True, "scheduled run"


# ── browser ─────────────────────────────────────────────────────────────────

def port_open() -> bool:
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", PORT)) == 0


def start_chrome():
    if port_open():
        log("Chrome (extract profile) already running; attaching")
        return None
    PROFILE.mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen([
        str(CHROME), f"--user-data-dir={PROFILE}", f"--remote-debugging-port={PORT}",
        "--no-first-run", "--no-default-browser-check", "--window-size=1400,900",
        # keep the page working while the screen is locked or the window is covered
        "--disable-features=CalculateNativeWinOcclusion",
        "--disable-backgrounding-occluded-windows", "--disable-renderer-backgrounding",
        "about:blank",
    ])
    for _ in range(40):
        if port_open():
            return proc
        time.sleep(0.5)
    raise RuntimeError("Chrome did not open its DevTools port")


def decline_cookies(page) -> None:
    try:
        if page.locator("#onetrust-pc-btn-handler").is_visible(timeout=3000):
            page.click("#onetrust-pc-btn-handler")
            page.wait_for_timeout(1500)
            page.locator("#onetrust-pc-sdk button", has_text="Reject All").first.click(timeout=5000)
            page.wait_for_timeout(1500)
            log("cookie banner: rejected non-essential cookies")
    except Exception as e:
        log(f"cookie banner: not handled ({e.__class__.__name__}); continuing")


def blocked(page) -> bool:
    t = (page.title() or "").lower()
    return "just a moment" in t or "attention required" in t


def set_nigeria(page) -> None:
    if page.locator("#screenerControls [data-test=flag-NG]").count():
        log("country already Nigeria")
        return
    page.locator("#screenerControls [data-test^=flag-]").first.click()
    page.wait_for_timeout(1000)
    box = page.locator("#screenerControls input[placeholder='Type to search']")
    if box.count():
        box.first.fill("Nigeria")
        page.wait_for_timeout(800)
    page.locator("#screenerControls").get_by_text("Nigeria", exact=True).first.click()
    page.wait_for_timeout(5000)
    if not page.locator("#screenerControls [data-test=flag-NG]").count():
        raise RuntimeError("could not set the country to Nigeria")
    log("country set to Nigeria")


def stock_count(page) -> int | None:
    txt = page.evaluate("document.body.innerText")
    m = re.search(r"([\d,]+)\s+Stocks Found", txt)
    return int(m.group(1).replace(",", "")) if m else None


READ_TABLE = r"""() => {
  const t = document.querySelector('[data-test=stock-screener-companies-block] table') || document.querySelector('table');
  if (!t) return null;
  const headers = [...t.querySelectorAll('thead th')].map(th => th.innerText.trim());
  const rows = [...t.querySelectorAll('tbody tr')].map(tr => [...tr.children].map(c => c.innerText.trim()));
  return {headers, rows};
}"""


def first_row(page) -> str:
    return page.evaluate("document.querySelector('table tbody tr')?.innerText || ''")


def is_disabled(loc) -> bool:
    return "cursor-not-allowed" in (loc.get_attribute("class") or "")


def go_to_page_one(page) -> None:
    prev = page.locator("[data-test=companies-previous-button]")
    for _ in range(12):
        if is_disabled(prev):
            return
        before = first_row(page)
        prev.click()
        wait_change(page, before)
    raise RuntimeError("could not get back to page 1")


def wait_change(page, before: str, secs: float = 15) -> None:
    end = time.time() + secs
    while time.time() < end:
        page.wait_for_timeout(500)
        if first_row(page) != before:
            page.wait_for_timeout(800)
            return
    raise RuntimeError("the table did not change after clicking")


def stable_table(page, headers, secs: float = 20):
    """Read the table once it has finished drawing: no blank headings (the page draws an empty
    frame first), the same headings as the earlier pages, and two reads in a row the same."""
    last, end = None, time.time() + secs
    while time.time() < end:
        t = page.evaluate(READ_TABLE)
        ok = t and t["rows"] and all(t["headers"][1:]) and (headers is None or t["headers"] == headers)
        if ok and t == last:
            return t
        last = t if ok else None
        page.wait_for_timeout(1000)
    return page.evaluate(READ_TABLE)


def read_tab(page, label: str) -> dict:
    sel = page.locator("[data-test=selected-companies-category-button]")
    if sel.inner_text().strip() != label:
        page.locator("[data-test=companies-category-button]").filter(has_text=re.compile(rf"^\s*{label}\s*$")).first.click()
    page.wait_for_timeout(5000)  # values can be stale if read straight after switching
    if sel.inner_text().strip() != label:
        raise RuntimeError(f"could not switch to the {label} view")
    go_to_page_one(page)
    headers, rows, seen_first = None, [], set()
    nxt = page.locator("[data-test=companies-next-button]")
    for _ in range(12):
        t = stable_table(page, headers)
        if not t or not t["rows"]:
            raise RuntimeError(f"{label}: no table on the page")
        if headers is None:
            headers = t["headers"]
        elif t["headers"] != headers:
            raise RuntimeError(f"{label}: columns changed between pages: {headers} -> {t['headers']}")
        key = "|".join(t["rows"][0])
        if key in seen_first:
            break
        seen_first.add(key)
        rows += t["rows"]
        if is_disabled(nxt):
            break
        before = first_row(page)
        nxt.click()
        wait_change(page, before)
    log(f"{label}: {len(rows)} rows, {len(headers)} columns")
    return {"headers": headers, "rows": rows}


def capture(day: dt.date) -> dict:
    from playwright.sync_api import sync_playwright
    proc = start_chrome()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.connect_over_cdp(f"http://127.0.0.1:{PORT}")
            ctx = browser.contexts[0]
            page = ctx.new_page()
            page.goto(URL, wait_until="load", timeout=90_000)
            page.wait_for_timeout(5000)
            if blocked(page):
                page.wait_for_timeout(15000)  # the check usually clears itself in a real browser
                if blocked(page):
                    raise RuntimeError("Cloudflare security check is showing on investing.com")
            decline_cookies(page)
            set_nigeria(page)
            n = stock_count(page)
            log(f"screener shows {n} stocks")
            cap = {"date": day.isoformat(), "source": URL, "stocks_found": n}
            for key, label in TABS:
                cap[key] = read_tab(page, label)
            page.close()
            return cap
    finally:
        if proc:
            proc.terminate()


# ── checks and summary ───────────────────────────────────────────────────────

def sanity(cap: dict) -> list[str]:
    errs = []
    counts = {k: len(cap[k]["rows"]) for k, _ in TABS}
    if len(set(counts.values())) != 1:
        errs.append(f"the three views have different row counts: {counts}")
    n = counts["valuation"]
    if n < MIN_STOCKS:
        errs.append(f"only {n} stocks read (expected about 141)")
    if cap.get("stocks_found") and cap["stocks_found"] != n:
        errs.append(f"the page says {cap['stocks_found']} stocks but {n} rows were read")
    return errs


def num(s) -> float | None:
    if s is None:
        return None
    s = str(s).replace("\xa0", " ").replace("NGN", "").replace("₦", "").replace(",", "").strip()
    mult = 1.0
    if s and s[-1] in "TBMK":
        mult = {"T": 1e12, "B": 1e9, "M": 1e6, "K": 1e3}[s[-1]]
        s = s[:-1]
    try:
        return float(s) * mult
    except ValueError:
        return None


def previous_prices(day: dt.date) -> tuple[dt.date | None, dict]:
    """Name -> Last Trade Price on the last day before `day` in the technical master.
    By name, not symbol: the screener flips between short and full symbols (ZENITHB / ZENITHBANK)."""
    import openpyxl
    wb = openpyxl.load_workbook(MASTER_DIR / "ngx_technical.xlsx", read_only=True)
    ws = wb.worksheets[0]
    rows = ws.iter_rows(values_only=True)
    head = list(next(rows))
    i_sym, i_px = head.index("Name"), head.index("Last Trade Price")
    best, prices = None, {}
    for r in rows:
        d = r[0]
        if not isinstance(d, dt.datetime) or d.date() >= day:
            continue
        if best is None or d.date() > best:
            best, prices = d.date(), {}
        if d.date() == best:
            prices[r[i_sym]] = num(r[i_px])
    wb.close()
    return best, prices


def summary(cap: dict, day: dt.date) -> tuple[str, list[str]]:
    flags = []
    v, t = cap["valuation"], cap["technical"]
    vi = {h: i for i, h in enumerate(v["headers"])}
    caps = sorted(((num(r[vi["Market Cap"]]) or 0, r[vi["Symbol"]], r[vi["Market Cap"]]) for r in v["rows"]), reverse=True)
    leaders = ", ".join(f"{s} {str(c).replace(chr(160), ' ')}" for _, s, c in caps[:5])

    ti = {h: i for i, h in enumerate(t["headers"])}
    prev_day, prev = previous_prices(day)
    moves, same = [], 0
    for r in t["rows"]:
        sym, px = r[ti["Name"]], num(r[ti["Last Trade Price"]])
        p0 = prev.get(sym)
        if px and p0:
            if px == p0:
                same += 1
            moves.append(((px / p0 - 1) * 100, sym, px))
    moves.sort()
    up = ", ".join(f"{s} {m:+.1f}% ({p:,.2f})" for m, s, p in reversed(moves[-3:]))
    down = ", ".join(f"{s} {m:+.1f}% ({p:,.2f})" for m, s, p in moves[:3])
    if moves and same / len(moves) > 0.97:
        flags.append(f"{same} of {len(moves)} prices are the same as {prev_day}: holiday or stale page?")
    names = {r[ti["Name"]] for r in t["rows"]}
    new = sorted(names - set(prev))
    gone = sorted(set(prev) - names)
    if new:
        flags.append("not on the previous day: " + ", ".join(map(str, new[:10])))
    if gone:
        flags.append("missing since the previous day: " + ", ".join(map(str, gone[:10])))
    text = (
        f"Data extract done: {day:%d %b %Y (%a)}, {len(v['rows'])} stocks x 3 tabs, saved "
        f"at {dt.datetime.now():%H:%M}.\n"
        f"Market cap leaders: {leaders}\n"
        f"Biggest movers vs {prev_day:%a %d %b}: up: {up}; down: {down}\n"
        f"Flags: {'; '.join(flags) if flags else 'none'}"
    )
    return text, flags


# ── upload to the server ─────────────────────────────────────────────────────

MSRE_DIR = Path(r"C:\Users\odbal\MoloneyStreetRe")
PYTHON = Path(sys.executable)
SSH_KEY = Path.home() / ".ssh" / "id_ed25519_vps"
OPENSSH = Path(r"C:\Windows\System32\OpenSSH")   # full path: Task Scheduler has a minimal PATH
VPS = "msre@moloneystreetre.com"
VPS_DIR = "/home/msre/MoloneyStreetRe/data/ngx"
FILES = ["ngx_valuation.xlsx", "ngx_technical.xlsx", "ngx_financials.xlsx"]


def upload() -> str:
    """Send the three master files to the server, the way the old office-PC task did (scp with the
    VPS key), but each to a temporary name first and then moved into place, so the server never
    reads a half-copied file. tools/screener_files.py (MoloneyStreetRe repo) checks them first:
    a damaged history file is never sent (22 Oct 2026: a Date column was overwritten)."""
    chk = subprocess.run([str(PYTHON), str(MSRE_DIR / "tools" / "screener_files.py"), str(MASTER_DIR)],
                         cwd=MSRE_DIR, capture_output=True, text=True, timeout=300)
    if chk.returncode != 0:
        raise RuntimeError("file check refused the upload: " + (chk.stdout + chk.stderr).strip()[-500:])
    ssh_opts = ["-i", str(SSH_KEY), "-o", "BatchMode=yes", "-o", "ConnectTimeout=30"]
    moves = []
    for name in FILES:
        tmp = f"{VPS_DIR}/{name[:-5]}.upload-tmp.xlsx"
        r = subprocess.run([str(OPENSSH / "scp.exe"), "-q", *ssh_opts, str(MASTER_DIR / name), f"{VPS}:{tmp}"],
                           capture_output=True, text=True, timeout=600)
        if r.returncode != 0:
            raise RuntimeError(f"upload of {name} failed: {(r.stderr or r.stdout).strip()[-300:]}")
        moves.append(f"mv -f '{tmp}' '{VPS_DIR}/{name}'")
    r = subprocess.run([str(OPENSSH / "ssh.exe"), *ssh_opts, VPS, " && ".join(moves)], capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise RuntimeError(f"moving the uploaded files into place failed: {(r.stderr or r.stdout).strip()[-300:]}")
    log("uploaded the three files to the server")
    return f"Uploaded to the server at {dt.datetime.now():%H:%M}."


def try_upload(st: dict) -> tuple[str, str]:
    try:
        return "done", upload()
    except Exception as e:
        log(f"upload failed: {e}")
        return "upload-failed", f"Saved on the computer, but NOT uploaded to the server: {e}"


# ── main ────────────────────────────────────────────────────────────────────

def keep_awake() -> None:
    """Stop Windows putting the PC back to sleep mid-run. After a timer wake it sleeps again after
    about 2 minutes without a keypress; this holds it awake until the script exits."""
    try:
        import ctypes
        ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
        ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)
    except Exception:
        pass


def excel_open(day: dt.date) -> list[str]:
    out = []
    for p in MASTER_DIR.glob("~$ngx_*.xlsx"):
        if dt.date.fromtimestamp(p.stat().st_mtime) == day:
            out.append(p.name[2:])
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--now", action="store_true", help="run now, whatever the time or status")
    ap.add_argument("--dry-run", action="store_true", help="read and check, write nothing to the master files")
    ap.add_argument("--no-upload", action="store_true", help="save on this computer only, don't send to the server")
    a = ap.parse_args()

    now = dt.datetime.now()
    day = now.date()
    go, why = due(now, a.now or a.dry_run)
    if not go:
        print(f"not running: {why}")
        return 0
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "run_extract.request").unlink(missing_ok=True)

    st = read_status()
    if st.get("date") != day.isoformat():
        st = {"date": day.isoformat(), "tries": 0}
    elif st.get("state") == "upload-failed" and not a.dry_run:
        # today's rows are already in the files: only the upload is left to do
        st["tries"] = st.get("tries", 0) + 1
        log(f"retrying the upload for {day}")
        state, msg = try_upload(st)
        text = (OUT / f"{day.isoformat()}-summary.txt").read_text(encoding="utf-8").strip()
        message = text.split("\nUploaded")[0].split("\nSaved on the computer")[0] + "\n" + msg
        (OUT / f"{day.isoformat()}-summary.txt").write_text(message + "\n", encoding="utf-8")
        st.update(state=state, message=message, finished=dt.datetime.now().isoformat(timespec="seconds"))
        write_status(st)
        with open(OUT / f"{day.isoformat()}.log", "a", encoding="utf-8") as f:
            f.write("\n".join(LOG_LINES) + "\n\n")
        return 0 if state == "done" else 1
    if not a.dry_run:
        st.update(state="running", tries=st.get("tries", 0) + 1, started=now.isoformat(timespec="seconds"))
        write_status(st)
    log(f"NGX data extract for {day} ({why}){' - DRY RUN' if a.dry_run else ''}")
    keep_awake()

    state, message = "failed", ""
    try:
        locked = excel_open(day)
        if locked:
            raise RuntimeError("Excel has " + ", ".join(locked) + " open; close it and the next try will run")
        cap = capture(day)
        cap_path = OUT / f"{day.isoformat()}{'-dry' if a.dry_run else ''}.json"
        cap_path.write_text(json.dumps(cap, ensure_ascii=False), encoding="utf-8")
        errs = sanity(cap)
        if errs:
            raise RuntimeError("; ".join(errs))
        when = dt.datetime.combine(day, dt.time())
        errs = appender.append_day(cap, MASTER_DIR, when, dry_run=True, log=log)
        if errs:
            # a check in the master files failed: don't retry, Yinka needs to look
            state, message = "stopped", "STOPPED, nothing written: " + "; ".join(errs)
            log(message)
        else:
            text, flags = summary(cap, day)
            if a.dry_run:
                state, message = "dry-run ok", "DRY RUN passed, nothing written.\n" + text
            else:
                errs = appender.append_day(cap, MASTER_DIR, when, backup_dir=MASTER_DIR / "_backups", log=log)
                if errs:
                    state, message = "stopped", "STOPPED, nothing written: " + "; ".join(errs)
                else:
                    state, message = "done", text
                    if not a.no_upload:
                        state, msg = try_upload(st)
                        message += "\n" + msg
            log(message)
    except Exception as e:
        message = f"failed: {e}"
        log(message)
        LOG_LINES.append(traceback.format_exc())

    with open(OUT / f"{day.isoformat()}.log", "a", encoding="utf-8") as f:
        f.write("\n".join(LOG_LINES) + "\n\n")
    if not a.dry_run:
        st.update(state=state, message=message, finished=dt.datetime.now().isoformat(timespec="seconds"))
        write_status(st)
        if state in ("done", "upload-failed"):
            (OUT / f"{day.isoformat()}-summary.txt").write_text(message + "\n", encoding="utf-8")
    return 0 if state in ("done", "dry-run ok") else 1


if __name__ == "__main__":
    sys.exit(main())
