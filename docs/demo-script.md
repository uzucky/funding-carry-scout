# Demo video script (under 3 minutes)

Every number below is copied from `out/memo-2026-12-10T180634.md` (fetched 2026-12-10 18:06 JST with a CoinGecko Pro key) — the same run as the README screenshots.
If the demo is re-recorded with a newer run, replace the numbers from that run's memo — do not edit numbers by hand.
Not advice to trade. The video says so at the start and at the end.


| Time | Screen | Narration |
|---|---|---|
| 0:00–0:20 | README top | "Perpetual funding can pay a steady carry, but the numbers are easy to get wrong: units, payment intervals, fees, and fake liquidity. Funding Carry Scout is for a trader who wants a short, sourced list of Solana tokens worth a closer look before putting money in: buy spot on a Solana DEX, short the perpetual on one exchange. It never trades, and this is not financial advice." |
| 0:20–1:00 | Terminal: Quick start commands (no run output) | "CoinGecko's derivatives endpoint gives funding rates and open interest per exchange. We checked the units against exchange APIs: the rate is a percent per payment, and many smaller tokens on Binance pay every 4 hours, not 8. Treating them as 8-hourly would halve the annual figure, so we use each exchange's real interval. For the 60 Solana tokens with the most perpetual open interest, GeckoTerminal data through the CoinGecko onchain API adds DEX liquidity, pools and safety flags." |
| 1:00–1:20 | Web view `out/memo-2026-12-10T180634.html` top: counts, settings, attribution (05-web-view.png) | "The memo opens with its data sources and settings: 15% a year, and $1 million of DEX liquidity in the top 3 pools. Both can be changed with environment variables. This run: 5 candidates, 31 to watch, 24 excluded." |
| 1:20–1:40 | Same memo, section "Pools dropped from liquidity", VIRTUAL lines | "Checking the numbers matters. One VIRTUAL pool showed $99 million of liquidity, with zero volume in 24 hours, and priced VIRTUAL at $1.30 against CoinGecko's $0.27. Pools more than 50% off CoinGecko's price are now dropped and listed in the memo." |
| 1:40–2:20 | Same memo, ZEREBRO section (03-token-section.png) | "Example candidate: ZEREBRO. Over the last 7 days Binance paid +34.3% annualized, positive in all 42 payments; Bybit paid only +11.0%. The trade sits on one exchange, so the tool uses the best one. With $10,000, the round trip costs about 2.54% and breaks even in about 27 days, if that rate continues. The assumptions are printed next to it: a 0.25% DEX fee, a 0.05% fallback futures fee, and a constant-product slippage model for a Raydium pool whose type we did not confirm." |
| 2:20–2:35 | Same memo, table rows PNUT and FARTCOIN | "Most tokens are not candidates. PNUT's conservative annual funding is only +4.2%. FARTCOIN's is negative, -13.5%, and negative funding cannot be collected with spot bought on a DEX." |
| 2:35–2:50 | `out/agent-prompt-2026-12-10T180634.md` (04-agent-prompt.png) | "Claude is optional: it runs only with --run and an API key, using only these numbers, citing a source for each claim, and never giving trade advice." |
| 2:50–3:00 | Attribution line | "Data provided by CoinGecko. On-chain data provided by GeckoTerminal. Research only, not financial advice." |

## Checks before recording

- Re-read each number against the memo shown in the video:
  - counts 5 / 31 / 24 (memo line 8)
  - thresholds 15% and $1,000,000 (memo line 11)
  - VIRTUAL: KAI / VIRTUAL pool $99.18M, pool price $1.303 vs CoinGecko $0.27, 24h volume $0 (memo line 207)
  - ZEREBRO: Binance +34.3% (42 payments, 100% positive), Bybit +11.0%, $10,000 round trip 2.54%, about 27 days, DEX 0.250%, futures 0.050% (fallback), raydium (memo lines 277–278)
  - PNUT +4.2% (memo line 38), FARTCOIN -13.5% (memo line 45)
- Keep the attribution line visible on any frame that shows CoinGecko / GeckoTerminal numbers.
- Narration length: 378 words in the table above (counted with a script, split on spaces). The built video (docs/video/demo-draft.mp4, synthetic voice at 150 words per minute) runs 2:48; the Time column is the plan, the built scenes run slightly longer or shorter.
- `out/` and the screenshots are from the 18:06 snapshot. On 2026-12-11 the memo, prompt and screenshots were regenerated from that same snapshot, so the memo now has the "negative funding: 13 of the watch tokens" line; all other numbers are unchanged. Later the same day the memo and prompt were switched to English output, again from the same snapshot (every number unchanged), and then the Bybit Innovation Zone fee (0.110%) was added, which changed only STONK's cost line ($10,000 round trip 4.63% → 4.74%, about 85 → 87 days).
