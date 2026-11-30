---
name: data-extract
description: Pull the day's NGX data from the investing.com stock screener (Valuation, Technical and Financials tabs) and append it to Yinka's three master Excel files. Runs by itself on Yinka's computer on weekdays from 17:00 London time; use this skill when Yinka says "data extract", "pull today's data" or "do the extract", or presses the Data extract button, to report on (or start) today's run.
---

# NGX Data Extract

Pulls the investing.com stock screener for every NGX-listed stock and adds today's rows to the three master files that feed the server's Nightly Refresh of moloneystreetre.com. The later steps (platform update, social posts) all depend on this being right, so accuracy beats speed.

**Timing.** The server runs on Lagos time: data check email 18:40 WAT, Vine Edge Daily 18:45 WAT, **Nightly Refresh 19:00 WAT**. Lagos is one hour ahead of London in winter (GMT) and level with it in summer (BST), so in winter the Nightly Refresh starts at **18:00 London**. The extract has to be finished, and the files on the server, before then.

## How it runs (hands-free, from 1 Dec 2026)
A script on Yinka's computer does the whole extract with no clicks and no Save dialog:
- `tools/ngx_extract_local.py`, run from the local clone `C:\Users\odbal\second-brain` by the Task Scheduler task **MSRe NGX Data Extract** (set up with `scripts/install_ngx_extract_task.ps1`). The task starts it every 10 minutes on weekdays from 17:00 to 21:30 London time; the script runs once a day from 17:00, retries a failed run at the next start (up to 4 tries), and otherwise exits at once.
- It opens the screener in Yinka's own Google Chrome, in a separate profile kept only for this (`%LOCALAPPDATA%\MoloneyStreetRe\chrome-extract`), rejects non-essential cookies, sets the country to Nigeria, reads the three tabs page by page, runs the quality checks below, backs up the masters to `_backups\<file>.<YYYY-MM-DD>-pre.xlsx` and appends today's rows.
- Then it uploads the three files to the server (Yinka approved this in the thread on 30 Nov 2026). `tools/screener_files.py` in the MoloneyStreetRe repo checks them first. Then it uses scp with the VPS key to send each to a temporary name and moves it into place. If the upload fails, `status.json` says `upload-failed` and the next start retries only the upload. `--no-upload` saves on the computer only. On days the script succeeds, the Admin upload isn't needed.
- Why Chrome and not a headless browser: Cloudflare stops Playwright-launched browsers with "Just a moment…" (the old office-PC download failed every day from 2 Nov 2026). An ordinary Chrome window that the script only attaches to goes straight through (tested 30 Nov 2026: same 141 rows and values as the browser-pane run).
- Results go to `C:\Users\odbal\MoloneyStreetRe\data\ngx\_extract\`: `status.json` (today's state: running, done, stopped or failed, with a message), `YYYY-MM-DD-summary.txt` (the summary below), `YYYY-MM-DD.json` (the capture) and `YYYY-MM-DD.log`.
- It needs the computer switched on and Yinka signed in to Windows. A locked screen is fine; the task wakes a sleeping computer if Windows wake timers are allowed.

## When Yinka asks for the extract (button or words)
1. Read `_extract\status.json` in the data folder (folder access, already approved).
2. **done** today: post `_extract\YYYY-MM-DD-summary.txt` (it ends with the upload time), plus anything worth flagging. **upload-failed**: the data is saved on the computer but not on the server; say so, and create the request file (step 4) to retry, or ask Yinka to upload in Admin → NGX Screener before 18:00 London (winter).
3. **running**: say so and check again in a few minutes.
4. **failed**, not run yet, or Yinka wants another go: create an empty file `_extract\run_extract.request`. The task picks it up at its next start (every 10 minutes, 17:00 to 21:30 on weekdays). Check `status.json` again after ~10 minutes and report.
5. **stopped** (a quality check failed: columns changed, row count, duplicate date): don't force it. Tell Yinka exactly which check failed.
6. If the computer can't be reached, nothing can run: say so. Use the manual steps below only when someone is at the computer and the script keeps failing.

## Holidays
Skip NGX public holidays (the screener will show the previous day's prices; flag it to Yinka rather than saving a duplicate day). The script flags a day where nearly every price matches the day before.

## Source
- Page: https://uk.investing.com/stock-screener
- Country filter: **NG** (Primary Listing: Nigeria, NGX). No other filters. Expect about **143 stocks** (141 until 24 Nov 2026; AIRTELAFRI and SEPLAT appeared on 25 Nov).
- Tabs, in this order: **Valuation**, **Technical**, **Financials**.
- The script uses Yinka's Chrome (extract profile). For the manual steps, use the built-in browser on Yinka's computer (site already allowed). If a cookie banner appears, choose the option that declines non-essential cookies.

## Master files
| Tab | File | Sheet |
|---|---|---|
| Valuation | `ngx_valuation.xlsx` | NGX_Valuation |
| Technical | `ngx_technical.xlsx` | NGX_Technicals |
| Financials | `ngx_financials.xlsx` | NGX_Financials |

Folder on Yinka's computer: `C:\Users\odbal\MoloneyStreetRe\data\ngx` (approved for this project). The same folder holds the daily NGX exchange files (`NGX_DD_MM_YYYY.xlsx`), `ngx_companies.xlsx` and the `_cache/` used by the scanner; don't touch those. `scanner/scripts/ngx_composite_score.py` reads the three files below, so their columns and cell style must not change. One row per stock per day. Columns: **Date**, then the tab's columns in page order (Name, Symbol, ...), then **Exchange** (left blank, as in recent rows). Cells keep the page text exactly: `NGN 79.40`, `16x`, `Upgrade to Pro+`.

## Manual steps (fallback only; the Blob download in step 3 opens a Save dialog someone must click)
1. Open the screener, set the country to NG, and confirm the stock count (about 141).
2. For each tab (Valuation, Technical, Financials):
   - Click the tab and wait for the table to load.
   - Load **every** row: the table is paged, 30 rows a page. Click page `1` in `[data-test=stocks-pagination]`, then `[data-test=companies-next-button]` until the first row stops changing.
   - Read the header cells and every row's cells from the table (JavaScript `innerText` on `thead th` and each `tbody tr`'s children; the first cell is a `th`), as text.
   - Switch views with the row "Overview | Insights | Valuation | Returns | Technical | Financials ..." (not the "Popular | Price | Valuation ..." filter chips). Wait ~5s after switching before reading, or values can be stale.
3. To get the capture off the page without retyping it, build the JSON in the page and trigger a Blob download (`ngx_capture_YYYY-MM-DD.json`); it lands in `C:\Users\odbal\Downloads` (request that folder once), then stage it. Save the capture as `projects/platform-enhancement/extracts/YYYY-MM-DD.json` in the format the script expects (see the top of `tools/ngx_extract_append.py`).
4. Check Excel isn't holding the files: if a fresh `~$ngx_*.xlsx` lock file is in the folder (today's date), ask Yinka to close Excel first. (An old one from 7 Nov is stale; ignore it.)
5. Stage the three master files into the container (`device_stage_files`, note each `mtimeMs`), then run a dry run first:
   `python3 tools/ngx_extract_append.py CAPTURE.json MASTER_DIR --dry-run`
6. If it passes, run it again without `--dry-run`, then copy the three updated files back with `device_commit_files`, passing each file's `expectedMtimeMs` so nothing Yinka changed in the meantime is overwritten. Before that, commit a dated copy of each original into `C:\Users\odbal\MoloneyStreetRe\data\ngx\_backups\` (an October technical file was corrupted once, so always keep the backup).
7. If the script stops, **do not force it**. Tell Yinka exactly which check failed (column change, wrong row count, duplicate date, header row in the data).
8. Post a short summary in the thread (format below).

## Quality checks (the script enforces these)
- Today's date is not already in the file (no double runs).
- Page columns match the master's columns. If investing.com renames, adds or drops a column, stop and ask.
- Row count within 10% of the previous day's count.
- No header rows pasted into the data, no blank names or symbols, no duplicate symbols.

Also eyeball before saving: prices actually changed from yesterday for most stocks (if nothing moved, the page may be stale or it was a holiday).

## Summary to Yinka (short)
```
Data extract done: 24 Nov 2026 (Tue), 141 stocks x 3 tabs, saved.
Market cap leaders: DANGCEM NGN 22.16T, MTNN NGN 17.54T, ...
Biggest movers vs yesterday: (top 3 up, top 3 down by Last Trade Price)
Flags: (anything odd, or "none")
```
This summary is also the figure check for the `daily-social-posts` skill later in the evening.

## Rules
- Data only: no commentary, no buy or sell views, in the summary or the files.
- Never invent or fill a missing value. Leave it blank exactly as the page shows it.
- Never edit or delete past rows. If an earlier day is wrong, tell Yinka and fix it only with a go-ahead.
- **Date** is a real Excel date shown as dd/mm/yyyy (built-in short date format, `mm-dd-yy` in openpyxl), same as earlier rows. Never yyyy-mm-dd.
- Percentages are stored as numbers, the way an Excel paste does it (`5.8%` -> 0.058); the script converts them.
- Fields marked `Upgrade to Pro+` are paywalled on the free account. Keep them as they are.

## Known history in the files
- Feb to Oct 2026 rows use `₦` and zeros for paywalled fields, and fill Exchange with `NGX`. From November 2026 rows use `NGN`, `Upgrade to Pro+` and a blank Exchange. New rows follow the newer style.
- 15 Oct 2026 in the Valuation file has a header row and a sector in the Exchange column, from a paste. Leave it; flag if a clean-up is wanted.
