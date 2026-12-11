"""第1段：BTC・ETH・SOL の無期限の資金調達率を CoinGecko /derivatives で取り、MEXC の公開 API と比べる。
出力：data/step1-<時刻>.json と、標準出力の表。"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scout import sources  # noqa: E402

COINS = {"bitcoin": "BTC", "ethereum": "ETH", "solana": "SOL"}


def main():
    at = sources.now_iso()
    print(f"Fetched at {at} / COINGECKO_API_KEY: {sources.key_status()}")
    rows, page = [], 1
    while True:  # per_page の上限は 250。足りるまでページを送る
        got = sources.coingecko("/derivatives", {
            "coin_ids": ",".join(COINS), "contract_type": "perpetual", "per_page": 250, "page": page})
        rows += got
        if len(got) < 250 or page >= 10:
            break
        page += 1
    print(f"CoinGecko /derivatives: {len(rows)} rows ({page} pages)")
    out = {"fetched_at": at, "key": sources.key_status(), "coingecko": rows, "mexc": {}, "compare": []}
    for cid, sym in COINS.items():
        r = [x for x in rows if x.get("coin_id") == cid]
        print(f"\n{sym}: {len(r)} CoinGecko perpetuals ({len({x['exchange_id'] for x in r})} exchanges)")
        m = sources.mexc_funding(f"{sym}_USDT")
        out["mexc"][sym] = m
        cg = [x for x in r if x["exchange_id"].startswith("mxc") or "MEXC" in x["market"]]
        cg = [x for x in cg if x["symbol"] == f"{sym}_USDT"]
        for x in cg:
            ratio = (x["funding_rate"] / m["fundingRate"]) if m["fundingRate"] else None
            c = {"coin": sym, "cg_market": x["market"], "cg_symbol": x["symbol"],
                 "cg_funding_rate": x["funding_rate"], "mexc_fundingRate": m["fundingRate"],
                 "mexc_collectCycle_h": m["collectCycle"], "ratio_cg_over_mexc": ratio,
                 "cg_last_traded_at": x["last_traded_at"], "mexc_timestamp_ms": m["timestamp"]}
            out["compare"].append(c)
            print(f"  MEXC check: CoinGecko {x['funding_rate']} / MEXC {m['fundingRate']}"
                  f" (cycle {m['collectCycle']}h) -> ratio {ratio if ratio is None else round(ratio, 1)}")
        if not cg:
            print("  MEXC row not found in CoinGecko")
        top = sorted(r, key=lambda x: x["open_interest"] or 0, reverse=True)[:5]
        for x in top:
            print(f"  {x['market'][:24]:24} {x['symbol'][:16]:16} funding_rate={x['funding_rate']:+.6f} OI=${(x['open_interest'] or 0)/1e9:.2f}B")
    os.makedirs("data", exist_ok=True)
    path = f"data/step1-{at[:19].replace(':', '')}.json"
    json.dump(out, open(path, "w"), ensure_ascii=False, indent=1)
    print(f"\nSaved: {path}")


if __name__ == "__main__":
    main()
