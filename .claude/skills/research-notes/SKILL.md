---
name: research-notes
description: Write MoloneyStreetRe research notes (a stock, sector or theme on the NGX, or a summary of research Yinka shares) and platform update notes (what's new on moloneystreetre.com), ready for Yinka to approve. Use when Yinka says "research note on X", "write up X", "summarise this research", "write up the platform update", "what's new note" or "release notes".
---

# Research Notes and Platform Update Notes

Two write-ups, one skill. Both feed the platform and subscriber growth (1,000 by March 2027), and both lay the ground for the first paid offer: the free summary pulls people in, the full note is the subscriber reward.

| Mode | Yinka says | Output |
|---|---|---|
| **A. Research note** | "research note on MTNN", "write up the banks", "summarise this research" (with a paste, PDF or link) | A Street Research note for the platform, plus a teaser for social |
| **B. Platform update note** | "write up the platform update", "what's new note", "release notes for the new stock page" | A What's New note for the site, a subscriber announcement and a short social announcement |

If the ask could be either, it's a research note when it's about the market and a platform update note when it's about the site.

---

## Mode A: Research note

### Inputs
1. **The subject:** one stock, a few stocks to compare, a sector (e.g. "tier-1 banks"), or a theme (e.g. "dividend season", "stocks near their 52-week low").
2. **Our data:** the three master Excel files from the daily data extract. Pull the figures with the snapshot tool instead of reading the sheets by eye:
   ```
   python3 tools/ngx_stock_snapshot.py MASTER_DIR MTNN [AIRTELAFRI ...] [--date YYYY-MM-DD] [--json OUT.json]
   ```
   MASTER_DIR is `C:\Users\odbal\MoloneyStreetRe\data\ngx` on Yinka's PC (stage the three files, or run it there), or the latest `/mnt/project-files/data-extract/YYYY-MM-DD/` copy. It prints price, price history (1 week, 1 month, 3 months, since February), valuation and financials, plus a comparison table when there is more than one symbol. Read-only.
3. **Tonight's platform view:** https://moloneystreetre.com/today.html (read it in the browser; curl is blocked) for the stock's score, tier and any tier change. The platform's own scores are the headline; the master-file figures back them up.
4. **Research Yinka shares** (annual report, results, a filing, an article, his own notes): summarise it in our words. Never copy whole paragraphs.
5. **NGX filings and corporate actions** (results dates, dividends, AGMs, rights issues) when they matter to the note.

If a figure is missing, write `[NUMBER: what is needed]`. Never fill a number from memory.

### Data watch-outs
- Columns our data source keeps behind a paywall come through as 0 or "Upgrade to Pro+". The tool shows them as n/a: leave them out, never report a zero.
- Banks don't report EBITDA, and their "free cash flow" swings with customer deposits. Use P/E, P/B, net profit, EPS and book value per share for banks instead.
- "Change from 52wk Low" is stored with an odd sign in the master file. Check the 52-week range against the price history before quoting it, or leave it out.
- The Buy/Sell signal columns in the technical file are never used in public text (the tool leaves them out on purpose).
- If a stock's data date is older than the others (it missed a day's extract), say "as of DD/MM/YYYY" for that stock.

### Structure (Street Research note)
Write it in this order. Full note: 600-900 words for one stock, up to 1,200 for a sector or comparison.

1. **Title:** plain and curious, not hype. E.g. "MTN Nigeria: big profits, thin equity. What's going on?" Under it: "The MoloneyStreetRe · Street Research · DD Mon YYYY".
2. **Key Takeaways** (heading always "Key Takeaways"; 3 bullet points, about 60 words): what the note finds, in words a beginner gets. This is the free part.
3. **What the company does and how it makes money** (2-3 sentences).
4. **The numbers, in plain words:** 4-6 key figures, each with what it means. Spell out jargon the first time: "Price to Earnings (P/E) of 11.5 times: you pay about ₦11.50 for every ₦1 of yearly profit." Compare with peers or the stock's own history where it helps.
5. **The price story:** how the price has moved (1 month, 3 months, since February), where it sits against its 50- and 200-day averages, in neutral words ("trading below its 200-day average"), never "oversold, buy".
6. **What to watch:** 2-4 upcoming things (results date, dividend, policy, FX) and the main risks. Every positive gets its risk next to it.
7. **Check it yourself:** 2-3 steps a reader can take on moloneystreetre.com to follow the stock.
8. **Footer:** "Research and education, not personal advice. Past performance is not a reliable guide to future results." Then "Full data and nightly scores at moloneystreetre.com."
9. **Signature and logo** (Yinka, 30 Nov 2026): every note ends with our small logo and the signature "Yinka Balogun / Founder, The MoloneyStreetRe / www.moloneystreetre.com". The publish pack adds it to every format (logo in `blog.html` and `blog.md`, from moloneystreetre.com/assets/FullLogo_NoBuffer.png; text signature in the LinkedIn and Facebook versions, where you add the logo as an image when posting). Don't type it into the note by hand.

### Teaser for social
After the note, write a short teaser set that the daily or weekend posting can use: Instagram/Facebook caption (60-100 words, hook first line), LinkedIn (100-150 words, analytical), X (under 280 characters), and WhatsApp Channel (3-4 lines). Each ends with the link and the disclaimer. Card text for `tools/make_card.py` if Yinka wants a card: label STREET RESEARCH, title, 2-4 sentence summary.

**YouTube Community post (Yinka, 10 Dec 2026):** every research note also gets a post for the Community tab of @moloneystreetre. Save it as `youtube-community-post.txt` in the note's pack folder: 80-150 words, hook first, the blog link, the disclaimer, plus an optional 4-option poll (a question about the reader's own habits, never "which stock will rise"). Make the image square, **1080 x 1080** (YouTube shows Community post images 1:1 and crops wider ones, so never use the 1200 x 630 blog share image; Yinka, 10 Dec 2026): `python3 tools/youtube_community_image.py <pack>/youtube-community-image.png --title "..." --date "DD Mon YYYY" --stat "+109%|what it is"` (up to three stats from the note). Neither Metricool nor vidIQ can publish Community posts (YouTube offers no way to post them by API), so Yinka pastes it in YouTube Studio (Create → Post, where it can be scheduled) at the same time as the teasers. Remind Yinka in the "done" message with the file link.

### Publish pack (LinkedIn, Facebook, blogs)
Once the note is written and checked, turn it into ready-to-post formats (Yinka, 30 Nov 2026):
```
python3 tools/research_publish_pack.py NOTE.md OUT_DIR --description "about 150 characters" --tags "NGX,NigerianStocks,<TICKER>,MSReAnalytics,Investing" [--url FINAL_PAGE_URL]
```
OUT_DIR is the note's own folder: `projects/platform-enhancement/research/YYYY-MM-DD-<slug>/`. It publishes only the `## Note` section (never the internal header) and refuses to run if the note mentions a data file or another platform. It writes:
| File | Use it for |
|---|---|
| `blog.html` | Our website or any blog that takes HTML. Has the title, meta description, social preview tags and article schema, in house colours. Open it in a browser and copy the article into a LinkedIn article or a blog editor: headings and bold paste across. |
| `blog.md` | WordPress, Ghost, Substack, Medium: Markdown with front matter (title, description, date, tags). |
| `linkedin-article.txt` | LinkedIn article (Write article): title on the first line, headings on their own lines. |
| `linkedin-post.txt` | The short LinkedIn feed post that points to the article or the site. |
| `facebook-post.txt` | The full note as one Facebook post: plain text, emoji headings, • bullets (Facebook shows no bold or headings). |
| `facebook-short.txt` | The short Facebook caption. |
Write the meta description yourself (under 160 characters, the hook in plain words). Pass `--url` only once the page's real address is known. Copy the whole folder to OneDrive `research\` with the note.

### Publish to the blog (Yinka, 3 Dec 2026)
Approved research notes go on the public blog at **moloneystreetre.com/blog/** (free to read, no login; Yinka chose "whole article free"). Every note gets a short, readable link, picked before the publish pack so `--url` and the teasers can use it: `https://moloneystreetre.com/blog/<slug>/`, e.g. `uac-of-nigeria-profits-up-price-sliding` (lower-case words joined by `-`, 3-6 words, company name first).

After Yinka approves the note, in the `moloneystreetre/moloneystreetreanalytics` repo:
```
git checkout -b update/blog-<slug> origin/main
python tools/build_blog.py --import <pack>/blog.md --slug <slug> --ticker <TICKER>
python tools/build_blog.py                                   # check it builds
python tools/ci_checks.py --base origin/main --head HEAD     # after committing
git push -u origin update/blog-<slug>
```
The first commit's subject is the name Yinka sees in Admin, e.g. "Blog: UAC of Nigeria, profits up fourfold". Then tell Yinka with a one-tap card: tick it in **Admin → Previews → Updates**, **Preview selected**, check `/admin/preview/blog/<slug>/`, **Approve & deploy**. Once it's live, the teasers link to the article. A blog-only update rebuilds just the blog, so it's live within a minute or two of deploying. To fix or take down an article, change or delete its file in `content/blog/` the same way.

---

## Mode B: Platform update note

### Inputs
What changed on moloneystreetre.com: Yinka's description, a list of changes or commits, screenshots, or the page itself (read it in the browser). Ask once for anything unclear: what changed, who it helps, where it lives on the site, and whether it's free or for subscribers.

### Structure
1. **What's New note for the site** (80-200 words): a title that says the benefit ("Now you can see every stock's 52-week range in one place"), the date, 1-3 short paragraphs (what it is, who it helps, where to find it), and a "how to use it" line. Beginner-first.
2. **Changelog line:** one line appended to `projects/platform-enhancement/changelog.md`: `DD/MM/YYYY · <change in plain words> · <page link>`. Create the file if it doesn't exist.
3. **Subscriber announcement** (WhatsApp Channel / email, 3-5 lines): the benefit up front, the link at the end.
4. **Social announcement:** one short post each for Instagram/Facebook, LinkedIn, X and Threads. Bigger updates can also become a voiced reel or video script: say so, and hand that to the `voiced-reel` or `video-script` skill if Yinka agrees.

Small fixes (typos, a bug fix nobody saw) only get a changelog line, not an announcement.

---

## Voice
- Public tone: professional with some humour (`.claude/rules/public-content.md`). Credible on markets, human and approachable.
- Short paragraphs, plain English, explain every bit of jargon, never talk down to experienced traders.
- Write the brand as **The MoloneyStreetRe** (capital T). Never all caps, never lower-case "the".
- British English. Dates in text as "30 Nov 2026"; dates in data as dd/mm/yyyy.
- For anything Yinka will read aloud (a reel or video from the note), follow `references/examples/yinka-script-style.md`.

## No other platforms or businesses, anywhere (Yinka, 30 Nov 2026)
Never name another platform, data provider, website or business (e.g. "investing.com", "NGX screener", news or research sites) in **any** write-up, note, teaser, card, file or message, internal records included. Every figure is MoloneyStreetRe's own: write "MSRe data" or "NGX market data". In the Source figures list, write only "MSRe data" or "NGX market data" plus the date, e.g. "MSRe data, 30/11/2026". No file names, tabs or tools (no "master file ngx_technical.xlsx"), and never where our data comes from. We promote The MoloneyStreetRe, not anyone else.

## Sources (public text)
Follow "Sources in public content" in `.claude/rules/public-content.md`:
- NGX information (prices, moves, market cap, filings, corporate actions) is stated as NGX market data or our MSRe data. No source names, no source logos.
- Never name other research, news or data sites in the note or the posts.
- A non-NGX fact (macro, a merger report): leave it out if you can. If it's essential, state it plainly without the outlet and flag it to Yinka in the drafts message.
- Every figure is traced in the internal **Source figures** list at the top of the file, as "MSRe data, DD/MM/YYYY" (no file names). It is never published.

## Compliance check (must pass before showing Yinka)
MoloneyStreetRe is not authorised by the FCA (UK) or SEC Nigeria, so everything is research and education only.
- No buy, sell or hold calls, no "undervalued so buy", no price targets or fair values, no "guaranteed", "risk-free", "can't lose", "to the moon", "double your money".
- Describe, don't recommend: "trades at 4.7 times earnings, below its peers" is fine; "cheap, get in now" is not.
- Every positive is paired with its main risk.
- Past performance always carries: "Past performance is not a reliable guide to future results."
- Footer disclaimer in the note and in every teaser: "Research and education, not personal advice."
- No promotion of brokers, apps, crypto or schemes.
- No figure without a source in the Source figures list.
- No other platform or business named anywhere in the file, the note or the teasers and no internal file names (search the draft for ".com", "screener", ".xlsx", "master file" and outlet names before showing Yinka).
Mark the file **Compliance: PASS** or list what needs Yinka's eye.

## Steps
1. Work out the mode and the subject. Ask in one line only if it truly can't be worked out.
2. Gather the inputs (snapshot tool, today.html, anything Yinka shared). Check figures against each other; flag mismatches.
3. Write the note and the teaser or announcement set.
4. Run the compliance check and fix anything that fails.
5. Save:
   - Research notes: `projects/platform-enhancement/research/YYYY-MM-DD-<slug>.md`
   - Platform update notes: `projects/platform-enhancement/updates/YYYY-MM-DD-<slug>.md` (+ the changelog line)
   - Research notes also get the publish pack (above) in `research/YYYY-MM-DD-<slug>/`.
   - Copy the note and its pack folder to OneDrive `C:\Users\odbal\OneDrive\PA MoloneyStreetRe\research\` (Yinka looks there).
6. Send Yinka the note and the teaser in one message, then an **Approve / Change something** decision card (`.claude/rules/approvals.md`). Recommend Approve only if compliance passed.
7. After approval: put the note on the blog as its own site update (see "Publish to the blog") and send Yinka the Admin preview step as a card; Yinka's Approve & deploy publishes it. Social teasers are scheduled through Metricool like the daily posts (LinkedIn on the Analytics profile only), at a time that doesn't clash with the 19:00 market posts or the 11:00 voiced reel. The YouTube Community post is the one teaser Yinka posts by hand (see "YouTube Community post" above). Notify Yinka when it's done.

## Output format
```markdown
# Research note: <title> (YYYY-MM-DD)
**Mode:** Research note / Platform update note
**Subject:** <symbols, sector or feature>
**Data as of:** DD/MM/YYYY
**Source figures:** (each figure + "MSRe data, DD/MM/YYYY"; no file names, no outside platforms)
**Compliance:** PASS / notes
**Flags for Yinka:** (non-NGX facts, mismatches, anything to check)

## Note
(the full note, ready to paste into the site)

## Teasers / Announcement
### Instagram / Facebook
### LinkedIn
### X
### Threads (platform updates)
### WhatsApp Channel
### Card text (optional)
```
