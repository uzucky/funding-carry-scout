# Funding Carry Scout

A read-only research tool for the **Trading & Financial Markets** track. It combines perpetual-futures funding rates from the CoinGecko API with Solana DEX liquidity and token-safety data (GeckoTerminal, via the CoinGecko API onchain endpoints), and sorts tokens into **candidate / watch / exclude** for a funding-rate carry: buy the token on a Solana DEX and short its perpetual on one exchange, so that price moves roughly cancel out and the funding payments remain. Every number in the output comes with its source and its assumptions.

**What it is not:** it does not trade, place orders, log in to exchanges, or connect a wallet. It does not recommend buying or selling, and it does not claim profits. Its goal is to get the numbers right and make the risks visible: fees, slippage, thin liquidity, unstable or negative funding, and unknown payment intervals. **Nothing here is financial advice.**

**Demo video (2:48):** https://youtu.be/xacPN2p5Gfk — the same file is in the repo at [`docs/video/demo-draft.mp4`](docs/video/demo-draft.mp4).

日本語の説明：[README.ja.md](README.ja.md)

## Try it in 10 seconds (no key, no network)

The repo includes the snapshot used for the demo (`data/step2-2026-12-10T180634.json`, fetched 2026-12-10 18:06 JST). Rebuild the memo from it:

```
python3 scout/memo.py data/step2-2026-12-10T180634.json   # → out/memo-2026-12-10T180634.md (candidate 5 / watch 31 / exclude 24)
python3 scout/html_view.py data/step2-2026-12-10T180634.json   # → out/memo-2026-12-10T180634.html (web view, opens offline)
python3 -m unittest discover -s tests
```

The memo step runs offline in well under a second in our test. To fetch fresh data instead, follow the Quick start below (about 30 minutes without a key, about 2 minutes with a Pro key).

## Quick start

Python 3, standard library only (no `pip install`).

```
cp .env.example .env               # optional: put your COINGECKO_API_KEY here (.env is git-ignored)
set -a; . ./.env; set +a
python3 scout/step1_funding.py     # BTC / ETH / SOL funding rates (CoinGecko) + unit check against MEXC
python3 scout/step1b_intervals.py  # funding payment interval per exchange (exchange public APIs)
python3 scout/step2_universe.py    # Solana tokens x perpetuals x DEX liquidity/safety
python3 scout/memo.py              # classify and write out/memo-*.md
python3 scout/html_view.py         # same memo as one offline web page: out/memo-*.html
python3 scout/agent.py             # write the Claude prompt to out/agent-prompt-*.md (no API call)
python3 -m unittest discover -s tests
```

- **No key needed.** Without a key the tool uses the keyless public CoinGecko API and the public GeckoTerminal API. The full pipeline (`step1_funding.py` → `step1b_intervals.py` → `step2_universe.py` → `memo.py` → `agent.py` → tests) ran without any key on 2026-12-10 and again on 2026-12-11 from a fresh clone (the suite had 42 and 51 tests on those days). `html_view.py` reads only the local snapshot. The current suite of 61 tests passes (checked 2026-12-13). It is slower: `step2_universe.py` took about 30 minutes without a key (it prints one line per token as it goes), and about 2 minutes with a Pro key.
- **With a key:** `COINGECKO_PLAN=auto` (default) calls `/ping` on the Pro endpoint and picks Pro or Demo.
- **Claude API is optional.** `scout/agent.py` only writes a prompt by default. It calls the Anthropic API only when you pass `--run` **and** `ANTHROPIC_API_KEY` is set.

## Configuration (`.env.example`)

All settings are environment variables. Copy `.env.example` to `.env` and edit. In `.env.example` the `SCOUT_*` defaults and the optional Claude lines are commented out (except `SCOUT_CEX_TAKER_BY_VENUE=`, left empty, which means "use the defaults"); uncomment a line to change it (the memo then lists it under the changed settings). Values are in percent unless noted.

| Variable | Default | Meaning |
|---|---|---|
| `COINGECKO_API_KEY` | (empty) | CoinGecko API key (Demo or Pro). Empty = keyless public API |
| `COINGECKO_PLAN` | `auto` | `auto` / `demo` / `pro` |
| `SCOUT_MIN_APR_PCT` | `15` | Minimum annualized funding (%) to be a candidate |
| `SCOUT_MIN_LIQ_USD` | `1000000` | Minimum DEX liquidity of the top 3 pools (USD) |
| `SCOUT_DEX_FEE_PCT` | `0.25` | DEX fee per side (%) |
| `SCOUT_CEX_TAKER_PCT` | `0.05` | Perp taker fee per side (%), used only when the exchange's fee is unknown |
| `SCOUT_CEX_TAKER_BY_VENUE` | built-in table | Per-exchange taker fee, e.g. `bybit=0.055,hyperliquid=0.045` |
| `ANTHROPIC_API_KEY` | (unset) | Optional. Used only by `scout/agent.py --run` |
| `SCOUT_MODEL` | `claude-sonnet-5-5` | Optional. Model for `--run` |

Built-in taker fees were read from the exchanges' public fee pages (Bybit perpetual 0.055%, Hyperliquid perps 0.045%, lowest tier; excerpts in `docs/src/`). Binance's fee page could not be read by our script, so Binance uses the 0.05% fallback. The memo prints, next to every cost, which fee was used and where it came from (public page / your override / the 0.05% fallback), and that costs are for a round trip (entry and exit). Unreadable values (text, negative numbers) fall back to the default with a warning.

## How it works

1. **Universe** — CoinGecko `/coins/markets` (`category=solana-ecosystem`, top 250 by market cap), keeping tokens that have a Solana mint address in `/coins/list` and dropping names that look like stablecoins or fund-like tokens (a word list: usd, dollar, eur, gold, treasury, yield, fund).
2. **Funding rates** — CoinGecko `/derivatives` (one row per exchange and contract). Rows with |rate| ≥ 0.3% are dropped as outliers. The 60 tokens with the largest perpetual open interest go to the next steps.
3. **Payment interval** — CoinGecko does not give the interval, so it is read from the exchanges' public APIs (Binance, Bybit, Gate, OKX, MEXC; Hyperliquid is hourly per its docs). Annualized rate = rate per payment × payments per year. Binance markets missing from its `fundingInfo` endpoint (which lists only symbols with an adjusted interval) are assumed to be 8-hourly, Binance's usual default — an unverified assumption. Markets on other exchanges whose interval cannot be read are left out of the annualized figure, and the memo shows the share of open interest whose interval is known.
4. **Solana side** — for each token: GeckoTerminal token info (mint/freeze authority, honeypot flag, GT score, top-10 holder share) and top pools (liquidity, 24h volume, DEX id).
5. **Pool sanity check** — a pool whose price for the token is more than 50% away from the CoinGecko price is dropped from the liquidity total and listed in the memo. (Example: a stale VIRTUAL pool reported $99.18M of liquidity while pricing VIRTUAL at $1.303 against CoinGecko's $0.27.)
6. **7-day history** — for tokens whose annualized funding is 10% or more, the funding actually paid over the past 7 days, from the Binance and Bybit public APIs. The interval is also checked from the payment timestamps.
7. **Classify**
   - *Exclude:* freeze authority; honeypot; DEX liquidity of the top 3 pools under $100k; for native Solana tokens also mint authority or GT score under 50.
   - *Watch:* best venue's 7-day APR below the threshold, or positive in under 70% of payments; without history, the lower of OI-weighted and median APR below the threshold, or known-interval OI under 30%; liquidity below the threshold; fewer than 3 exchanges; top-10 holders over 90%; bridged tokens (e.g. Wormhole assets) with mint authority or a low GT score.
   - *Candidate:* everything else.
   - Negative funding is never a candidate: the perp buyer receives it, and the reverse trade needs borrowed spot, which is not modeled.
8. **Costs** — round-trip fees on both legs plus a slippage estimate from pool liquidity (x*y=k; pools on concentrated-liquidity DEXs are flagged because the estimate does not hold there), and days to break even if the 7-day rate continued.
9. **Memo / agent** — `out/memo-*.md` lists every token with reasons and sources. `scout/agent.py` builds a prompt that tells Claude to use only the given numbers, cite a source for each claim, state cost assumptions, and never recommend trades.

## How Coingecko API is used

| Endpoint | Used for |
|---|---|
| `/derivatives` | Funding rate (% per payment), open interest, 24h volume per exchange and contract |
| `/coins/markets` (`category=solana-ecosystem`) | Token universe (top 250 by market cap) and the reference price for the pool sanity check |
| `/coins/list?include_platform=true` | Solana mint address, and whether the token also lives on other chains (bridged) |
| `/ping` (Pro endpoint) | Detect whether the key is Pro or Demo |
| `/onchain/networks/solana/tokens/{address}/info` | GT score, mint/freeze authority, honeypot flag, holder distribution |
| `/onchain/networks/solana/tokens/{address}/pools` | Pool liquidity (`reserve_in_usd`), 24h volume, DEX id, token price in the pool |

Without a key, the onchain calls go to the public GeckoTerminal API (`api.geckoterminal.com/api/v2`) with the same paths.

Things we checked against the raw data (details in `NOTES.md`):
- `funding_rate` from `/derivatives` is a **percent per payment**, not a fraction and not per 8 hours. Example: MEXC BTC_USDT was 0.0022 on CoinGecko and 0.000022 on MEXC's own API.
- Many smaller tokens on Binance pay every 4 hours. Treating them as 8-hourly halves the annualized rate.
- Values are rounded (a tiny negative rate can show as 0.0), and one market returned an outlier (-0.333%), so rows with |rate| ≥ 0.3% are dropped.

## How Solana is used

Solana is the spot leg. A token is in scope only if it has a Solana mint address and a perpetual market somewhere. For each token the tool reads, from Solana DEX data (via GeckoTerminal / CoinGecko onchain):
- liquidity of the top pools and which DEX they are on (used for the liquidity threshold and the slippage estimate),
- mint and freeze authority (a token that can still be frozen is excluded; a native token whose issuer can still mint is excluded, while a bridged token with mint authority, e.g. a Wormhole asset, is put on watch instead, because the bridge holding that authority is normal),
- honeypot flag, GT score and top-10 holder share.

The tool only reads data. It does not connect a wallet or send transactions.

## Example output

Demo run: `out/memo-2026-12-10T180634.md` (fetched 2026-12-10 18:06 JST with a CoinGecko Pro key, default settings). 60 tokens: **5 candidate, 31 watch, 24 exclude.**

The five candidates, copied from that memo. "Candidate" means "worth a closer look", not "trade this". All five have only about $2–4M of DEX liquidity, and the cost estimate assumes the 7-day rate continues, which it may not.

| Token | Best venue: 7-day paid APR | DEX liquidity (top 3 pools) | $10,000 round trip | Days to break even | Perp fee used |
|---|---|---|---|---|---|
| JELLYJELLY | Binance +23.3% | $3.65M | 1.74% | about 27 | 0.050% (fallback) |
| BAN | Binance +29.2% | $2.05M | 2.62% | about 33 | 0.050% (fallback) |
| ARC | Bybit +43.0% | $2.36M | 2.33% | about 20 | 0.055% (Bybit public page) |
| ZEREBRO | Binance +34.3% | $2.08M | 2.54% | about 27 | 0.050% (fallback) |
| STONK | Bybit +19.9% | $2.43M | 4.74% | about 87 | 0.110% (Bybit Innovation Zone, public page) |

Data provided by [CoinGecko](https://www.coingecko.com) (funding, open interest). On-chain data provided by [GeckoTerminal](https://www.geckoterminal.com) via CoinGecko API (DEX liquidity). 7-day paid funding: Binance / Bybit public APIs. DEX fee 0.25% per side in every row.

### Data attribution

Printed at the top and at the end of the memo (verbatim from `scout/memo.py`); a shorter source line is printed under the memo's table:

> Data provided by [CoinGecko](https://www.coingecko.com) (funding rates and open interest: CoinGecko API /derivatives; token list: /coins/markets, /coins/list) / On-chain data provided by [GeckoTerminal](https://www.geckoterminal.com) (via the CoinGecko API onchain endpoints: DEX liquidity, pools, safety values) / Rates actually paid over the past 7 days: Binance and Bybit public APIs

The wording follows the approved phrases in CoinGecko's [attribution guide](https://brand.coingecko.com/resources/attribution-guide) (read 2026-12-11), placed directly above and below the data.

### Screenshots

Each image shows CoinGecko / GeckoTerminal data, so the attribution above applies to all of them (the web view also prints it above and below the table and in a fixed footer). Not trade advice. No numbers were typed by hand: images 2 and 3 are cut from `out/memo-2026-12-10T180634.md` and `out/agent-prompt-2026-12-10T180634.md` by [`docs/screenshots/render.py`](docs/screenshots/render.py); image 1 is the web view rendered by [`docs/screenshots/render_web.py`](docs/screenshots/render_web.py).

**1. Web view** — `python3 scout/html_view.py` writes `out/memo-<stamp>.html`: one offline page, no external assets. Count cards, settings, the classification table (click a header to sort, filter by class, click a token for its sources, 7-day history, cost estimate and safety). It uses the same functions as the Markdown memo, and `tests/test_html_view.py` checks that the counts and every number in the table match. Open it with `open out/memo-2026-12-10T180634.html` (macOS) or any browser.

![Web view: counts, settings, classification table](docs/screenshots/05-web-view.png)

**2. One candidate** — funding source, Solana address (GeckoTerminal), 7-day paid funding, cost estimate with its assumptions, safety.

![Token section for ZEREBRO](docs/screenshots/03-token-section.png)

_Data provided by [CoinGecko](https://www.coingecko.com) · On-chain data provided by [GeckoTerminal](https://www.geckoterminal.com)_

**3. Agent prompt** — the rules given to Claude (only given numbers, cite sources, no trade advice). The Claude API is not called by default.

![Agent prompt](docs/screenshots/04-agent-prompt.png)

## Limits

- Funding is a snapshot plus a 7-day history; it can change or flip sign at any time.
- Slippage uses a constant-product approximation; concentrated-liquidity pools are only flagged. The pool type of the candidates' largest pools (Raydium, Orca) was not confirmed.
- Fees for exchanges other than Bybit and Hyperliquid use the 0.05% fallback unless you set them.
- Bybit perpetuals in its Innovation Zone pay a higher taker fee (0.110% at VIP 0, public fee page). Which tokens are in it comes from Bybit's instruments API (`data/bybit-innovation.json`, written by `step1b_intervals.py`). The demo list was fetched on 2026-12-11, a day after the 2026-12-10 snapshot; STONK is in it.
- Safety values that GeckoTerminal does not report (honeypot, mint or freeze authority shown as `unknown`, top-10 holder share missing) are not treated as failures. All five demo candidates show `honeypot unknown`. "Candidate" means no red flag was found, not that the token was proven safe.
- Borrowing spot for negative funding is not modeled; those tokens stay on watch. The current code also counts them in the memo and, when the reverse side would clear the APR threshold, notes the mirrored APR (borrow cost and borrowable size are not checked). In the demo run, 13 of the 31 watch tokens have negative funding (memo summary line); the memo and prompt were regenerated from the same 18:06 snapshot on 2026-12-11. That added the negative-funding line and, after the Bybit Innovation Zone fee (0.110%) was added, the fee in the settings line and STONK's cost line ($10,000 round trip 4.63% → 4.74%); no other number changed.
- Transfer costs between the DEX and the exchange, margin requirements and liquidation risk on the short leg are not modeled.
- The 50% pool price limit is a fixed value; a small pool with a correct price can be dropped, which errs toward showing less liquidity.
- Nothing here is financial advice.

## Repository layout

- `scout/` — the tool: `step1_funding.py`, `step1b_intervals.py`, `step2_universe.py` (fetching), `sources.py` (API access), `intervals.py` (payment intervals), `history.py` (7-day history), `pools.py` (pool sanity check), `judge.py` (classification), `costs.py`, `config.py`, `memo.py`, `html_view.py` (web view), `agent.py`
- `tests/` — unit tests (judge, costs, history, config, pools, attribution, agent prompt order, web view matches the memo, Bybit Innovation Zone fee); 61 tests, no network
- `data/` — fetched snapshots used to build the memo (`data/raw/` is not committed)
- `out/` — generated memos and agent prompts
- `docs/src/` — excerpts of the API docs and fee pages we relied on
- `docs/screenshots/` — README images and the script that renders them
- `docs/demo-script.md` — script for the demo video
- `NOTES.md` — working notes (Japanese): what was checked, how, and what is still unverified
