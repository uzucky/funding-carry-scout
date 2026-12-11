"""第2段：Solana の DEX で現物が取れ、無期限先物もある銘柄を集め、資金調達率と、DEX の流動性・安全性を1つにまとめる。
- 銘柄の候補：CoinGecko /coins/markets（category=solana-ecosystem、時価総額の上位250）のうち、/coins/list で Solana の住所がある物
- 資金調達率：CoinGecko /derivatives（coin_ids で絞る）
- 流動性・安全性：CoinGecko の onchain（鍵が無ければ同じ会社の GeckoTerminal 公開 API）の token info と top pools
出力：data/step2-<時刻>.json"""
import json
import os
import statistics
import sys
import time


def nap(sec):
    """鍵なしのときだけ間を空ける（Pro の鍵なら短く）。"""
    time.sleep(0.3 if sources._plan() == "pro" else sec)

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scout import sources  # noqa: E402
from scout.intervals import Intervals  # noqa: E402
from scout import history  # noqa: E402
from scout.pools import split_by_price  # noqa: E402

STABLE_WORDS = ("usd", "dollar", "eur", "gold", "treasury", "yield", "fund")
OUTLIER_ABS_PCT = 0.3  # |funding_rate| がこの % 以上の行は外れ値として除く（12/9 に Globe が -0.333% を出していた）


def solana_candidates(limit=250):
    mk = sources.coingecko("/coins/markets", {"vs_currency": "usd", "category": "solana-ecosystem",
                                              "order": "market_cap_desc", "per_page": limit, "page": 1})
    nap(3)
    allp = {x["id"]: (x.get("platforms") or {}) for x in sources.coingecko("/coins/list", {"include_platform": "true"})}
    plat = {k: v.get("solana") for k, v in allp.items()}
    out = []
    for x in mk:
        addr = plat.get(x["id"])
        name = (x["id"] + " " + x["name"]).lower()
        if not addr or any(w in name for w in STABLE_WORDS):
            continue
        out.append({"coin_id": x["id"], "symbol": x["symbol"].upper(), "name": x["name"], "solana_address": addr,
                    "market_cap": x.get("market_cap"), "price": x.get("current_price"),
                    # Solana のほかにも住所がある＝橋渡しで来た銘柄の見込み（発行の権限は橋の仕組みが持つ）
                    "other_chains": sorted(k for k, v in allp.get(x["id"], {}).items() if v and k != "solana")})
    return out


def perps_for(ids, chunk=40):
    """coin_ids は一度に多く渡すと 502 になったので、40 件ずつに分ける。"""
    rows = []
    for i in range(0, len(ids), chunk):
        page = 1
        while True:
            got = sources.coingecko("/derivatives", {"coin_ids": ",".join(ids[i:i + chunk]),
                                                     "contract_type": "perpetual", "per_page": 250, "page": page})
            rows += got
            nap(3)
            if len(got) < 250 or page >= 20:
                break
            page += 1
    return rows


def summarize_funding(rows, iv=None):
    ok = [x for x in rows if x.get("funding_rate") is not None and abs(x["funding_rate"]) < OUTLIER_ABS_PCT]
    if not ok:
        return None
    w = sorted(ok, key=lambda x: x.get("open_interest") or 0, reverse=True)
    rates = [x["funding_rate"] for x in ok]
    known = []  # 間隔が分かった行の年率（%）
    for x in ok:
        h = iv.hours(x["market"], x["symbol"]) if iv else None
        x["_interval_h"] = h
        if h:
            known.append((x["funding_rate"] * 24 / h * 365, x.get("open_interest") or 0))
    k_oi = sum(o for _, o in known)
    apr_oiw = (sum(a * o for a, o in known) / k_oi) if k_oi else None
    oi = sum(x.get("open_interest") or 0 for x in ok)
    oiw = (sum(x["funding_rate"] * (x.get("open_interest") or 0) for x in ok) / oi) if oi else None
    return {"n_tickers": len(ok), "n_exchanges": len({x["exchange_id"] for x in ok}),
            "dropped_outliers": len(rows) - len(ok),
            "median_pct": statistics.median(rates),
            "oi_weighted_pct": oiw,
            "apr_oi_weighted_known_pct": apr_oiw,  # 間隔が分かった市場だけで、建玉加重の年率
            "apr_coverage_oi_share": (k_oi / oi) if oi else 0,  # その市場が建玉に占める割合
            "apr_median_known_pct": statistics.median(a for a, _ in known) if known else None,  # 建玉で重みを付けた平均。小さな取引所の既定値に引っぱられにくい
            "rows": [{k: x.get(k) for k in ("market", "symbol", "funding_rate", "_interval_h", "open_interest", "volume_24h")} for x in w],
            "top_oi_market": w[0]["market"], "top_oi_symbol": w[0]["symbol"], "top_oi_rate_pct": w[0]["funding_rate"],
            "total_oi_usd": sum(x.get("open_interest") or 0 for x in ok),
            "volume_24h_usd": sum(x.get("volume_24h") or 0 for x in ok)}


def onchain(addr, ref_price=None):
    info = sources.onchain(f"/networks/solana/tokens/{addr}/info")["data"]["attributes"]
    nap(2.2)
    pools = sources.onchain(f"/networks/solana/tokens/{addr}/pools", {"page": 1})["data"]
    nap(2.2)
    # 12/10 17時台：プールの中の値段が CoinGecko の値段から50%超ずれたプールは外す（VIRTUAL の $100M の件。scout/pools.py）
    n_all = len(pools)
    pools, dropped = split_by_price(pools, addr, ref_price)
    p = [x["attributes"] for x in pools]
    # 12/10：一番大きいプールの DEX の id も残す（費用の見込みで、プールの形を見分けるため）
    big = max(pools, key=lambda x: float(x["attributes"].get("reserve_in_usd") or 0)) if pools else None
    liq = sorted((float(x.get("reserve_in_usd") or 0) for x in p), reverse=True)
    vol = sum(float((x.get("volume_usd") or {}).get("h24") or 0) for x in p)
    h = info.get("holders") or {}
    return {"gt_score": info.get("gt_score"), "gt_verified": info.get("gt_verified"),
            "mint_authority": info.get("mint_authority"), "freeze_authority": info.get("freeze_authority"),
            "is_honeypot": info.get("is_honeypot"),
            "holders_count": h.get("count"),
            "top10_pct": float((h.get("distribution_percentage") or {}).get("top_10") or 0) or None,
            "n_pools": len(p), "n_pools_fetched": n_all, "pools_dropped_price": dropped, "liquidity_top_pool_usd": liq[0] if liq else 0, "liquidity_top3_usd": sum(liq[:3]),
            "dex_volume_24h_usd": vol,
            "top_pool": (big["attributes"].get("name") if big else None),
            "top_pool_dex": (((big.get("relationships") or {}).get("dex") or {}).get("data") or {}).get("id") if big else None}


def main(limit=250, max_onchain=60):
    # 12/10：ファイルやパイプへ出すときも進み具合が1行ずつ見えるように（鍵なしでは10分以上かかり、何も出ないと止まって見えた）
    sys.stdout.reconfigure(line_buffering=True)
    at = sources.now_iso()
    print(f"Fetched at {at} / COINGECKO_API_KEY: {sources.key_status()}")
    cands = solana_candidates(limit)
    print(f"Tokens with a Solana address: {len(cands)}")
    nap(3)
    rows = perps_for([c["coin_id"] for c in cands])
    print(f"/derivatives: {len(rows)} rows")
    by = {}
    for r in rows:
        by.setdefault(r["coin_id"], []).append(r)
    iv = Intervals()
    items = []
    for c in cands:
        f = summarize_funding(by.get(c["coin_id"], []), iv)
        if f:
            items.append({**c, "funding": f})
    print(f"Tokens with a perpetual: {len(items)}")
    items.sort(key=lambda x: x["funding"]["total_oi_usd"], reverse=True)
    for it in items[:max_onchain]:
        try:
            it["onchain"] = onchain(it["solana_address"], it.get("price"))
        except Exception as e:
            it["onchain"] = {"error": repr(e)[:200]}
        f = it["funding"]
        a1, a2 = f.get("apr_oi_weighted_known_pct"), f.get("apr_median_known_pct")
        if a1 is not None and a2 is not None and max(a1, a2) >= 10:  # 年率が高めの物だけ履歴を見る
            it["history"] = history.for_item(it, iv)
        print(f"  {it['symbol']:8} funding median {it['funding']['median_pct']:+.4f}% exchanges {it['funding']['n_exchanges']:3}"
              f" DEX liquidity top3 ${it['onchain'].get('liquidity_top3_usd', 0)/1e6:8.2f}M gt_score {it['onchain'].get('gt_score')}")
    os.makedirs("data", exist_ok=True)
    path = f"data/step2-{at[:19].replace(':', '')}.json"
    json.dump({"fetched_at": at, "key": sources.key_status(), "outlier_abs_pct": OUTLIER_ABS_PCT,
               "sources": {"candidates": "CoinGecko /coins/markets category=solana-ecosystem + /coins/list include_platform",
                           "funding": "CoinGecko /derivatives", "onchain": sources.onchain_base()},
               "items": items}, open(path, "w"), ensure_ascii=False, indent=1)
    print(f"Saved: {path}")


if __name__ == "__main__":
    main()
