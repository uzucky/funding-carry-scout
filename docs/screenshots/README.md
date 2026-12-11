# Screenshots (the submission README uses 05, 03 and 04)

Taken 2026-12-10, retaken 2026-12-11 from `out/*-2026-12-10T180634.md` with `python3 docs/screenshots/render.py` (needs Google Chrome; standard library only). The script cuts line ranges from the generated files, renders them as HTML and screenshots them with headless Chrome, so no numbers are typed by hand. To retake after a new run, change `STAMP` in the script.

Shots:
1. `01-memo-summary.png` — top of `out/memo-*.md`: attribution line, settings line, counts (candidate / watch / exclude).
2. `02-memo-table.png` — the classification table with the source note under it.
3. `03-token-section.png` — one candidate's section: funding source, Solana address (GeckoTerminal), 7-day history, cost estimate with its assumptions line.
4. `04-agent-prompt.png` (optional) — `out/agent-prompt-*.md` showing the system rules (only given numbers, cite sources, no trade advice).
5. `05-web-view.png` — the HTML view `out/memo-*.html` (made by `python3 scout/html_view.py`), taken with `python3 docs/screenshots/render_web.py`: header, counts, settings, the sortable table with class badges, and the CoinGecko / GeckoTerminal attribution (above the table and in the fixed bar at the bottom).

All of these show CoinGecko / GeckoTerminal data. Keep the attribution line visible in the shot, or keep the attribution text from the main README next to the images.
