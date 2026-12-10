# Funding Carry Scout

A read-only research tool for the **Trading & Financial Markets** track. It combines perpetual-futures funding rates from the CoinGecko API with Solana DEX liquidity and token-safety data (GeckoTerminal, via the CoinGecko API onchain endpoints), and sorts tokens into **candidate / watch / exclude** for a funding-rate carry (buy spot on a Solana DEX, short the perpetual on one exchange). Every number in the output comes with its source and its assumptions.

**What it is not:** it does not trade, place orders, log in to exchanges, or recommend buying or selling. It does not claim profits. Its goal is to show the numbers correctly and make the risks visible (fees, slippage, thin liquidity, unstable funding, unknown payment intervals).

日本語の説明：[README.ja.md](README.ja.md)

## Quick start

Python 3 standard library only (no `pip install`).

```
cp .env.example .env               # optional: put your COINGECKO_API_KEY here (.env is git-ignored)
set -a; . ./.env; set +a
python3 scout/step1_funding.py     # BTC / ETH / SOL funding rates (CoinGecko) + unit check against MEXC
python3 scout/step1b_intervals.py  # funding payment interval per exchange (exchange public APIs)
python3 scout/step2_universe.py    # Solana tokens x perpetuals x DEX liquidity/safety (about 3 min with a Pro key; about 30 min without a key)
python3 scout/memo.py              # classify and write out/memo-*.md
python3 scout/agent.py             # write the Claude prompt to out/agent-prompt-*.md (no API call)
python3 -m unittest discover -s tests
```

- **No key:** it falls back to the keyless public CoinGecko API and the public GeckoTerminal API (slower: `step2_universe.py` took about 30 minutes in our keyless test on 2026-12-10, printing one line per token as it goes). Everything in Quick start, including the tests, runs without any key.
- **With a key:** `COINGECKO_PLAN=auto` (default) checks `/ping` on the Pro endpoint and picks Pro or Demo.
- **Claude API is optional.** `scout/agent.py` only writes a prompt by default. It calls the Anthropic API only when you pass `--run` **and** `ANTHROPIC_API_KEY` is set.

## Configuration (`.env`)

All settings are environment variables. Copy `.env.example` and edit. Values are in percent unless noted.

| Variable | Default | Meaning |
|---|---|---|
| `COINGECKO_API_KEY` | (empty) | CoinGecko API key. Empty = keyless public API |
| `COINGECKO_PLAN` | `auto` | `auto` / `demo` / `pro` |
| `SCOUT_MIN_APR_PCT` | `15` | Minimum annualized funding (%) to be a candidate |
| `SCOUT_MIN_LIQ_USD` | `1000000` | Minimum DEX liquidity of the top 3 pools (USD) |
| `SCOUT_DEX_FEE_PCT` | `0.25` | DEX fee per side (%) |
| `SCOUT_CEX_TAKER_PCT` | `0.05` | Perp taker fee per side (%), used only when the exchange's fee is unknown |
| `SCOUT_CEX_TAKER_BY_VENUE` | built-in table | Per-exchange taker fee, e.g. `bybit=0.055,hyperliquid=0.045` |
| `ANTHROPIC_API_KEY` | (empty) | Optional. Used only by `scout/agent.py --run` |
| `SCOUT_MODEL` | `claude-sonnet-5-5` | Optional. Model for `--run` |

Built-in taker fees were read from the exchanges' public fee pages (Bybit perpetual 0.055%, Hyperliquid perps 0.045%, lowest tier). The memo prints, next to every cost, which fee was used and where it came from (public page / your override / the 0.05% fallback), and that costs are for a round trip (entry and exit).

## How it works

1. **Funding rates** — CoinGecko `/derivatives` (one row per exchange and contract).
2. **Payment interval** — CoinGecko does not give the interval, so it is read from the exchanges' public APIs (Binance, Bybit, Gate, OKX, MEXC; Hyperliquid is hourly). Annualized rate = rate per payment × payments per year. Markets with an unknown interval are left out of the annualized figure, and the memo shows the share of open interest whose interval is known.
3. **Solana side** — for each token: GeckoTerminal token info (mint/freeze authority, honeypot flag, GT score, holder concentration) and top pools (liquidity, 24h volume, DEX id).
4. **7-day history** — for tokens that look interesting, the funding actually paid over the past 7 days from the Binance and Bybit public APIs.
5. **Classify** — exclude (freeze authority; honeypot; DEX liquidity of the top 3 pools under $100k; for native Solana tokens also mint authority or GT score under 50) → watch (best venue's 7-day APR below the threshold, or positive in under 70% of payments; without history, the lower of OI-weighted and median APR below the threshold, or known-interval OI under 30%; liquidity below the threshold; fewer than 3 exchanges; top-10 holders over 90%; bridged tokens with mint authority or a low GT score) → candidate. Negative funding is never a candidate, because the reverse trade needs borrowed spot.
6. **Costs** — round-trip fees on both legs plus a slippage estimate from pool liquidity (x*y=k; pools on concentrated-liquidity DEXs are flagged because the estimate does not hold there), and days to break even.
7. **Memo / agent** — `out/memo-*.md` lists every token with reasons and sources. `scout/agent.py` builds a prompt that tells Claude to use only the given numbers, cite a source for each claim, state cost assumptions, and never recommend trades.

## How CoinGecko API is used

| Endpoint | Used for |
|---|---|
| `/derivatives` | Funding rate (% per payment), open interest, 24h volume per exchange and contract |
| `/coins/markets` (`category=solana-ecosystem`) | Token universe (top 250 by market cap) |
| `/coins/list?include_platform=true` | Solana mint address, and whether the token also lives on other chains (bridged) |
| `/ping` (Pro endpoint) | Detect whether the key is Pro or Demo |
| `/onchain/networks/solana/tokens/{address}/info` | GT score, mint/freeze authority, honeypot flag, holder distribution |
| `/onchain/networks/solana/tokens/{address}/pools` | Pool liquidity (`reserve_in_usd`), 24h volume, DEX id |

Without a key, the onchain calls go to the public GeckoTerminal API (`api.geckoterminal.com/api/v2`) with the same paths.

Things we checked against the raw data (details in `NOTES.md`):
- `funding_rate` from `/derivatives` is a **percent per payment**, not a fraction and not per 8 hours. Example: MEXC BTC_USDT was 0.0022 on CoinGecko and 0.000022 on MEXC's own API.
- Many smaller tokens on Binance pay every 4 hours. Treating them as 8-hourly halves the annualized rate.
- Values are rounded (a tiny negative rate can show as 0.0), and one market returned an outlier, so rows with |rate| ≥ the outlier limit are dropped.

## How Solana is used

Solana is the spot leg. A token is in scope only if it has a Solana mint address and a perpetual market somewhere. For each token the tool reads, from Solana DEX data (via GeckoTerminal / CoinGecko onchain):
- liquidity of the top pools and which DEX they are on (used for the liquidity threshold and the slippage estimate),
- mint and freeze authority (a token that can still be frozen is excluded; a native token whose issuer can still mint is excluded, while a bridged token with mint authority, e.g. a Wormhole asset, is put on watch instead, because the bridge holding that authority is normal),
- honeypot flag, GT score and top-10 holder share.

The tool only reads data. It does not connect a wallet or send transactions.

## Example output

The memo starts with the settings used and a summary, then a table, then one section per non-excluded token with its sources and cost estimate. Data attribution printed in the memo (verbatim from `scout/memo.py`):

> Data: CoinGecko（https://www.coingecko.com 。資金調達率・建玉＝CoinGecko API /derivatives、銘柄の一覧＝/coins/markets・/coins/list）／On-chain data: GeckoTerminal（CoinGecko API の onchain エンドポイント経由。DEX の流動性・プール・安全性の値）／過去7日に払われた率：Binance・Bybit の公開 API

In English: *Data: CoinGecko (https://www.coingecko.com) — funding rates and open interest from CoinGecko API `/derivatives`, token list from `/coins/markets` and `/coins/list`. On-chain data: GeckoTerminal (via CoinGecko API onchain endpoints) — DEX liquidity, pools and safety. 7-day paid funding: Binance and Bybit public APIs.*

### Screenshots

Rendered from the demo output `out/memo-2026-12-10T180634.md` and `out/agent-prompt-2026-12-10T180634.md` by [`docs/screenshots/render.py`](docs/screenshots/render.py) (no numbers typed by hand; the caption under each image names the source lines). Each one shows CoinGecko / GeckoTerminal data, so the attribution above applies to all of them. Not trade advice.

**1. Summary** — attribution, settings and counts (candidate / watch / exclude).

![Memo summary: attribution, settings, counts](docs/screenshots/01-memo-summary.png)

**2. Classification table** — first 12 of 60 rows, with the source note under the table.

![Classification table](docs/screenshots/02-memo-table.png)

**3. One candidate** — funding source, Solana address (GeckoTerminal), 7-day paid funding, cost estimate with its assumptions, safety.

![Token section for ZEREBRO](docs/screenshots/03-token-section.png)

**4. Agent prompt** — the rules given to Claude (only given numbers, cite sources, no trade advice). The Claude API is not called by default.

![Agent prompt](docs/screenshots/04-agent-prompt.png)

## Limits

- Funding is a snapshot plus a 7-day history; it can flip sign.
- Slippage uses a constant-product approximation; concentrated-liquidity pools are only flagged.
- Fees for exchanges other than Bybit and Hyperliquid use the 0.05% fallback unless you set them.
- Borrowing spot for negative funding is not modeled; those tokens stay on watch. The memo counts them and, when the reverse side would clear the APR threshold, notes the mirrored APR (borrow cost and borrowable size are not checked).
- Nothing here is financial advice.

## Repository layout

- `scout/` — the tool (`step1_funding.py`, `step1b_intervals.py`, `step2_universe.py`, `judge.py`, `costs.py`, `config.py`, `history.py`, `memo.py`, `agent.py`, `sources.py`)
- `tests/` — unit tests (judge, costs, history, config, attribution)
- `data/` — fetched snapshots used to build the memo (`data/raw/` is not committed)
- `out/` — generated memos and agent prompts
- `docs/src/` — excerpts of the API docs and fee pages we relied on
- `NOTES.md` — working notes (Japanese): what was checked, how, and what is still unverified
