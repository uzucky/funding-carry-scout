# Demo video script (draft, under 3 minutes)

Draft written by the hourly run on 2026-12-10 (14時台), numbers updated in the 18時台 run. Every number below is copied from
`out/memo-2026-12-10T180634.md` (fetched 2026-12-10 18:06 JST with a CoinGecko Pro key).
If the demo is re-recorded with a newer run, replace the numbers from that run's memo — do not edit numbers by hand.
Not advice to trade. The video should say so at the start and the end.

日本語メモ：台本は英語（提出の審査が英語の見込み【推測】）。読み上げの目安は1分あたり約130語【推測：一般的な目安で、確かめていない】。

| Time | Screen | Narration (approx.) |
|---|---|---|
| 0:00–0:20 | README top | "Funding Carry Scout finds Solana tokens where a funding-rate carry might be worth a closer look: buy the token on a Solana DEX, short its perpetual on one exchange, and collect funding. It never trades and never claims profit. It shows the numbers, the costs, and the risks, with sources." |
| 0:20–0:50 | Terminal: `step2_universe.py` running | "Step 1: CoinGecko's `/derivatives` gives funding rates and open interest across exchanges. One thing we had to verify: CoinGecko's funding rate is a percent per payment, and many smaller tokens on Binance pay every 4 hours, not 8. Treating them as 8-hour rates halves the annual figure, so we convert with each exchange's real interval. Step 2: for 60 Solana tokens with perpetuals, GeckoTerminal data via the CoinGecko onchain API gives DEX liquidity, pools, and safety flags." |
| 0:50–1:20 | `out/memo-…md` top: attribution, settings, counts | "The memo classifies each token. This run: 5 candidates, 31 to watch, 24 excluded. The settings line shows the thresholds — 15% annual, $1M DEX liquidity in the top 3 pools — and every one of them can be changed with environment variables." |
| 1:20–2:05 | Candidate section: ZEREBRO | "Example: ZEREBRO. Binance actually paid +34.3% annualized over the last 7 days, positive in all 42 payments; Bybit paid only +11.0%. The trade is built on one exchange, so the classification uses the best one. Costs: with $10,000, the round trip costs about 2.54% and takes about 27 days to break even, if that rate continues. The assumptions are printed next to it: 0.25% DEX fee, 0.05% futures fee as a default because Binance's fee page could not be read, and an x*y=k slippage model for a Raydium pool whose type we did not confirm." |
| 2:05–2:30 | Table: watch rows (FARTCOIN, PNUT) | "Most tokens are not candidates. PNUT's funding works out to only +4.2% a year, below the 15% line. FARTCOIN's is negative, -13.5% a year, and a negative rate cannot be collected with spot bought on a DEX." |
| 2:30–2:50 | `out/agent-prompt-…md` | "Optionally, Claude writes a short note per token. It is only called with `--run` and an API key; the prompt allows only the numbers in the data, requires a source for each claim, and forbids trade advice." |
| 2:50–3:00 | Attribution line | "Data: CoinGecko, and on-chain data from GeckoTerminal. This is research, not financial advice." |

## Checks before recording
- Re-read each number against the memo used in the video (ZEREBRO +34.3% / +11.0% / 42 payments / 2.54% / 27 days; counts 5 / 31 / 24; PNUT +4.2%; FARTCOIN -13.5%).
- Keep the attribution line visible on any frame that shows CoinGecko / GeckoTerminal numbers.
- Narration length: 352 words in the table above (counted with a script, split on spaces), so about 2.5–3 minutes at 120–140 words per minute【推測：話す速さは一般的な目安】. Time it once out loud; cut the 2:05–2:30 row first if it runs long.
