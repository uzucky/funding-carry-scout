"""第1段の続き：資金調達の間隔（何時間ごとに払うか）を、各取引所の公開 API で確かめる。
CoinGecko の funding_rate には間隔が付いていないので、年率に直すにはこれが要る。"""
import json
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scout import sources  # noqa: E402

SYMS = ["BTC", "ETH", "SOL"]


def get(url, data=None):
    req = urllib.request.Request(url, data=data, headers={**sources.UA, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode())


def binance():
    adj = {x["symbol"]: x["fundingIntervalHours"] for x in get("https://fapi.binance.com/fapi/v1/fundingInfo")}
    # fundingInfo に載っていない銘柄は 8 時間と見なす【未確認：Binance の文書で確かめていない】
    return {s: (adj.get(f"{s}USDT", 8), "in fundingInfo" if f"{s}USDT" in adj else "not in fundingInfo -> default 8h") for s in SYMS}


def bybit():
    out = {}
    for s in SYMS:
        x = get(f"https://api.bybit.com/v5/market/instruments-info?category=linear&symbol={s}USDT")["result"]["list"][0]
        out[s] = (int(x["fundingInterval"]) / 60, "fundingInterval (minutes)")
    return out


def okx():
    out = {}
    for s in SYMS:
        x = get(f"https://www.okx.com/api/v5/public/funding-rate?instId={s}-USDT-SWAP")["data"][0]
        out[s] = ((int(x["nextFundingTime"]) - int(x["fundingTime"])) / 3.6e6, "nextFundingTime − fundingTime")
    return out


def gate():
    return {s: (get(f"https://api.gateio.ws/api/v4/futures/usdt/contracts/{s}_USDT")["funding_interval"] / 3600,
                "funding_interval (seconds)") for s in SYMS}


def mexc():
    return {s: (sources.mexc_funding(f"{s}_USDT")["collectCycle"], "collectCycle (hours)") for s in SYMS}


def bybit_innovation():
    """Bybit USDT perpetuals in the Innovation Zone (symbolType "innovation"); their taker fee is higher
    (docs/src/fee-bybit.md). Saved to data/bybit-innovation.json and used by scout/costs.py."""
    coins, cursor = set(), ""
    while True:
        r = get("https://api.bybit.com/v5/market/instruments-info?category=linear&limit=1000" + (f"&cursor={cursor}" if cursor else ""))["result"]
        coins |= {x["baseCoin"] for x in r["list"] if x.get("symbolType") == "innovation" and x.get("quoteCoin") == "USDT"}
        cursor = r.get("nextPageCursor")
        if not cursor:
            return sorted(coins)


def main():
    res = {}
    for name, fn in [("binance_futures", binance), ("bybit", bybit), ("okex_swap", okx), ("gate_futures", gate), ("mxc_futures", mexc)]:
        try:
            res[name] = fn()
        except Exception as e:  # 取れない所は取れないと書く
            res[name] = {"error": repr(e)[:200]}
    print(json.dumps(res, ensure_ascii=False, indent=1))
    os.makedirs("data", exist_ok=True)
    json.dump({"fetched_at": sources.now_iso(), "intervals_h": res}, open("data/intervals.json", "w"), ensure_ascii=False, indent=1)
    try:
        inn = bybit_innovation()
        json.dump({"fetched_at": sources.now_iso(), "source": "https://api.bybit.com/v5/market/instruments-info?category=linear (symbolType=innovation)",
                   "base_coins": inn}, open("data/bybit-innovation.json", "w"), indent=1)
        print(f"Bybit Innovation Zone: {len(inn)} USDT perpetuals -> data/bybit-innovation.json")
    except Exception as e:
        print(f"Bybit Innovation Zone list not fetched: {e!r}"[:200])


if __name__ == "__main__":
    main()
