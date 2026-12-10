# Screenshots (2–4, for the submission README)

Taken 2026-12-10 (retaken 18時台) from `out/*-2026-12-10T180634.md` with `python3 docs/screenshots/render.py` (needs Google Chrome; standard library only). The script cuts line ranges from the generated files, renders them as HTML and screenshots them with headless Chrome, so no numbers are typed by hand. To retake after a new run, change `STAMP` in the script.

Shots:
1. `01-memo-summary.png` — top of `out/memo-*.md`: attribution line, settings line, counts (candidate / watch / exclude).
2. `02-memo-table.png` — the classification table with the source note under it.
3. `03-token-section.png` — one candidate's section: funding source, Solana address (GeckoTerminal), 7-day history, cost estimate with its assumptions line.
4. `04-agent-prompt.png` (optional) — `out/agent-prompt-*.md` showing the system rules (only given numbers, cite sources, no trade advice).

All of these show CoinGecko / GeckoTerminal data. Keep the attribution line visible in the shot, or keep the attribution text from the main README next to the images.
