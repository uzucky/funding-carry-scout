"""第4段：step2 の結果を判定し、出典つきのメモ（Markdown）を書く。売買の勧めではない。
使い方：python3 scout/memo.py [data/step2-*.json]（省くと一番新しい物）"""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scout.judge import annualized_pct, judge  # noqa: E402
from scout import costs  # noqa: E402
from scout import judge as judge_mod  # noqa: E402
from scout.config import CONFIG  # noqa: E402

ORDER = {"candidate": 0, "watch": 1, "exclude": 2}


CG = "Data provided by [CoinGecko](https://www.coingecko.com)"
GT = "On-chain data provided by [GeckoTerminal](https://www.geckoterminal.com)"
# 出典表示の文言は CoinGecko の公式の attribution guide の承認済みの書き方に合わせた
# （https://brand.coingecko.com/resources/attribution-guide 、2026-12-11 に読んだ）。
ATTRIBUTION = (f"{CG} (funding rates and open interest: CoinGecko API /derivatives; token list: /coins/markets, /coins/list) / "
               f"{GT} (via the CoinGecko API onchain endpoints: DEX liquidity, pools, safety values) / "
               "Rates actually paid over the past 7 days: Binance and Bybit public APIs")


def key_label(v):
    """step2 の JSON の "key"（鍵の有無）を英語で出す。12/11 より前のデータは日本語で入っているので置き換える。"""
    if not isinstance(v, str):
        return str(v)
    if v.startswith("あり（") and v.endswith("）"):
        return f"set ({v[3:-1]})"
    if v.startswith("なし"):
        return "none (runs on the public API without a key)"
    if v.startswith("あるが"):
        return "present but not key-shaped (likely a placeholder; runs on the public API without a key)"
    return v


def cost_summary(it):
    """往復の費用と元が取れるまでの日数の見込み、その前提を辞書で返す（メモとエージェントの指示文で共用）。
    履歴の年率か流動性が無ければ None。"""
    hv = {k: v for k, v in (it.get("history") or {}).items() if isinstance(v, dict) and v.get("apr_pct") is not None}
    o = it.get("onchain") or {}
    liq = o.get("liquidity_top_pool_usd")
    if not hv or not liq:
        return None
    venue, best = max(hv.items(), key=lambda kv: kv[1]["apr_pct"])
    apr = best["apr_pct"]
    sizes = []
    for n in (1_000, 10_000):
        c = costs.round_trip_cost_frac(n, liq, venue, it.get("symbol"))
        d = costs.breakeven_days(n, liq, apr, venue, it.get("symbol"))
        sizes.append({"notional_usd": n, "round_trip_pct": round(c * 100, 2),
                      "breakeven_days": None if d is None else round(d)})
    notes = [costs.assumptions_text(venue, it.get("symbol"))]
    iv = best.get("interval_h_observed")
    if iv:
        notes.append(f"Payment interval in the history: every {iv} hours")
    dex = o.get("top_pool_dex")
    kind = costs.pool_kind(dex) if dex else None
    if kind == "concentrated":
        notes.append(f"The largest pool ({dex}) is concentrated liquidity, so slippage departs from the x*y=k estimate (direction unknown)")
    elif dex:
        notes.append(f"The largest pool ({dex}) type was not checked; slippage assumed x*y=k")
    else:
        notes.append("Pool type unknown (old data); slippage assumed x*y=k")
    return {"venue": venue, "apr_7d_pct": round(apr, 1), "sizes": sizes, "assumptions": notes,
            "source": "fees: exchange fee pages / settings; slippage: GeckoTerminal pool reserve (via CoinGecko API onchain)"}


def _cost_line(it, why=None):
    """候補・様子見の銘柄に、往復の費用と、元が取れるまでの日数の見込みを書く（scout/costs.py）。"""
    cs = cost_summary(it)
    if cs is None:
        return "- Cost estimate: not shown (no APR history or no liquidity)"
    parts = [f"${z['notional_usd']:,}: round trip {z['round_trip_pct']:.2f}%, breakeven in about {z['breakeven_days']} days"
             if z["breakeven_days"] else f"${z['notional_usd']:,}: round trip {z['round_trip_pct']:.2f}%" for z in cs["sizes"]]
    return (f"- Cost estimate (assuming {cs['venue']}'s past-7-day APR of {cs['apr_7d_pct']:+.1f}% continues): " + " / ".join(parts) +
            ". " + ". ".join(cs["assumptions"]))


def dropped_pool_items(items):
    """値段のずれで流動性の合計から外したプールの説明の一覧（各1文、先頭の "- " なし）。メモとウェブのページで共用。"""
    L = []
    for it in items:
        for p in (it.get("onchain") or {}).get("pools_dropped_price") or []:
            L.append(f"{it['symbol']}: {p['name']} ({p['dex']}), reserve ${p['reserve_in_usd']/1e6:,.2f}M dropped. "
                     f"Price in pool ${p['price_in_pool_usd']:.4g} vs CoinGecko ${p['ref_price_usd']:.4g}, off by {p['price_dev_pct']:.0f}%; "
                     f"24h volume ${p['volume_24h_usd']:,.0f}")
    return L


DROPPED_TITLE = "Pools dropped from liquidity (price off by more than 50%; GeckoTerminal prices checked against CoinGecko)"


def dropped_pool_lines(items):
    """値段のずれで流動性の合計から外したプールの節（scout/pools.py）。無ければ空。"""
    L = ["- " + x for x in dropped_pool_items(items)]
    if not L:
        return []
    return [f"## {DROPPED_TITLE}", ""] + L + [""]


def settings_line(cfg=None):
    """メモの冒頭に書く、使った設定の1行（決定1・2）。"""
    cfg = CONFIG if cfg is None else cfg
    venues = ", ".join(f"{k} {v*100:.3f}%" for k, v in sorted(costs.CEX_TAKER_BY_VENUE.items()))
    ov = ", ".join(cfg.get("overridden") or []) or "none (all defaults)"
    inn = (f", Bybit Innovation Zone {costs.BYBIT_INNOVATION_TAKER*100:.3f}%" if costs.cex_taker_source("bybit", "")[1] == "verified" and costs.BYBIT_INNOVATION is not None
           else ", Bybit Innovation Zone not applied" if "bybit" in costs.CEX_TAKER_BY_VENUE else "")
    return (f"- Settings: min APR {judge_mod.MIN_APR_PCT:g}%; min DEX liquidity (top 3) ${judge_mod.MIN_LIQ_TOP3_USD:,.0f}; "
            f"DEX fee {costs.DEX_FEE*100:.3f}%; perp taker fee {venues}{inn} (other exchanges {costs.CEX_TAKER*100:.3f}%). "
            f"Changed via environment variables: {ov}")


TABLE_HEAD = ["Class", "Token", "APR OI-weighted", "APR median", "OI share with known interval", "Exchanges",
              "Open interest", "DEX liquidity (top 3)", "GT score", "Reasons"]
TABLE_NOTE = (f"{CG} (APR, exchanges, open interest: /derivatives) / {GT} (DEX liquidity, GT score; via the CoinGecko API onchain endpoints)")


def load(path=None):
    """step2 の JSON を読み、(データ, 判定して並べた行) を返す。行は ((区分, 理由), 銘柄)。メモとウェブのページで共用。"""
    path = path or sorted(glob.glob("data/step2-*.json"))[-1]
    d = json.load(open(path))
    rows = [(judge(it), it) for it in d["items"] if "onchain" in it]

    def _cons(f):
        a, b = f.get("apr_oi_weighted_known_pct"), f.get("apr_median_known_pct")
        return min(a, b) if a is not None and b is not None else -999
    rows.sort(key=lambda r: (ORDER[r[0][0]], -_cons(r[1]["funding"])))
    return d, rows


def counts(rows):
    """(区分ごとの数, 様子見のうち負の資金調達率の数)。"""
    count = {k: sum(1 for (kk, _), _ in rows if kk == k) for k in ORDER}
    n_neg = sum(1 for (kk, why), _ in rows if kk == "watch" and any(judge_mod.NEG_MARK in w for w in why))
    return count, n_neg


def summary_lines(d, rows):
    """メモの冒頭の箇条書き（先頭の "- " なし）。"""
    count, n_neg = counts(rows)
    return [f"Universe: {len(rows)} tokens (spot on a Solana DEX and a perpetual future; sorted by perpetual open interest, largest first)",
            f"Result: candidate {count['candidate']} / watch {count['watch']} / exclude {count['exclude']}",
            f"Negative funding: {n_neg} of the watch tokens (the perp long side receives the payment; the reverse trade needs borrowed spot and is not covered by this tool)",
            f"CoinGecko API key: {key_label(d['key'])}",
            settings_line()[2:],
            f"Sources: funding rate = {d['sources']['funding']} (unit: % per payment; annualized with each exchange's payment interval; markets with an unknown interval are left out of the APR; see NOTES.md); "
            f"candidate tokens = {d['sources']['candidates']}; Solana side = {d['sources']['onchain']} (token info, top pools)",
            f"Outliers: rows with |funding_rate| ≥ {d['outlier_abs_pct']}% were removed"]


def table_cells(k, why, it):
    """表の1行のセル（TABLE_HEAD の順）。"""
    f, o = it["funding"], it["onchain"]
    fa = lambda v: "" if v is None else f"{v:+.1f}%"  # noqa: E731
    return [k, it["symbol"], fa(f.get("apr_oi_weighted_known_pct")), fa(f.get("apr_median_known_pct")),
            f"{f.get('apr_coverage_oi_share', 0):.0%}", f"{f['n_exchanges']}", f"${f['total_oi_usd']/1e6:,.0f}M",
            f"${(o.get('liquidity_top3_usd') or 0)/1e6:,.2f}M",
            f"{'' if o.get('gt_score') is None else round(o['gt_score'])}", " / ".join(why)]


def gt_info_url(d, it):
    return f"{d['sources']['onchain']}/networks/solana/tokens/{it['solana_address']}/info"


def _v(x):
    return "unknown" if x is None else x


def token_lines(d, k, why, it):
    """銘柄ごとの出典の箇条書き（先頭の "- " なし）。"""
    f, o = it["funding"], it["onchain"]
    return [f"Funding rate: CoinGecko /derivatives?coin_ids={it['coin_id']}. Largest-OI market {f['top_oi_market']} {f['top_oi_symbol']}: {f['top_oi_rate_pct']:+.4f}%",
            f"Solana address: {it['solana_address']} (GeckoTerminal: https://www.geckoterminal.com/solana/tokens/{it['solana_address']} ; API: {gt_info_url(d, it)})",
            f"Largest pool (GeckoTerminal): {o.get('top_pool')} / pools: {o.get('n_pools')} / DEX 24h volume ${(o.get('dex_volume_24h_usd') or 0)/1e6:,.2f}M",
            "Past-7-day APR (rates actually paid; exchange public APIs): " + (", ".join(f"{k} {v['apr_pct']:+.1f}% ({v['n']} payments, {v['positive_share']:.0%} positive)" for k, v in (it.get("history") or {}).items() if isinstance(v, dict) and v.get("apr_pct") is not None) or "not checked"),
            _cost_line(it, why)[2:],
            f"Safety (GeckoTerminal): mint {_v(o.get('mint_authority'))}, freeze {_v(o.get('freeze_authority'))}, honeypot {_v(o.get('is_honeypot'))}, top 10 holders " + (f"{o.get('top10_pct')}%" if o.get('top10_pct') is not None else "unknown") + " (unknown values are not treated as failures)"]


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else sorted(glob.glob("data/step2-*.json"))[-1]
    d, rows = load(path)
    count, _ = counts(rows)
    L = [f"# Funding Carry Scout memo ({d['fetched_at']})", "",
         "> Not trade advice. This is a triage to decide what to research first. Funding rates are what exchanges pay, and they change.", "",
         f"> {ATTRIBUTION}", ""]
    L += ["- " + x for x in summary_lines(d, rows)]
    L += ["", "| " + " | ".join(TABLE_HEAD) + " |", "|" + "---|" * len(TABLE_HEAD)]
    for (k, why), it in rows:
        L.append("| " + " | ".join(table_cells(k, why, it)) + " |")
    L += ["", f"_{TABLE_NOTE}_", ""]
    L += dropped_pool_lines([it for _, it in rows])
    L += ["## Sources per token", ""]
    for (k, why), it in rows:
        if k == "exclude":
            continue
        L += [f"### {it['symbol']} ({it['name']}) — {k}"] + ["- " + x for x in token_lines(d, k, why, it)] + [""]
    L += ["---", "", ATTRIBUTION, ""]
    os.makedirs("out", exist_ok=True)
    out = "out/memo-" + os.path.basename(path).replace("step2-", "").replace(".json", ".md")
    open(out, "w").write("\n".join(L))
    print(out, count)


if __name__ == "__main__":
    main()
