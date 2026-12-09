"""資金調達率の履歴（過去7日）。1回の取得だけでは、たまたまの高さかどうか分からないため。
Binance と Bybit の公開 API（鍵なし）で、実際に払われた率を取り、年率の平均と、正だった回の割合を出す。"""
import time

from scout import sources

DAYS = 7


def _apr(rates_frac, interval_h):
    return (sum(rates_frac) / len(rates_frac)) * 100 * 24 / interval_h * 365 if rates_frac else None


def observed_interval_h(times_ms):
    """払われた時刻（ミリ秒）の間の中央値を、1・2・4・8時間のうち近い物に丸める。2回未満なら None。
    12/10 の直し：設定の間隔（fundingInfo など）が実際とずれていないかを、履歴そのもので確かめるため。"""
    t = sorted(times_ms)
    gaps = sorted((b - a) / 3_600_000 for a, b in zip(t, t[1:]) if b > a)
    if not gaps:
        return None
    med = gaps[len(gaps) // 2]
    return min((1, 2, 4, 8), key=lambda h: abs(h - med))


def _summary(rates, times, interval_h):
    obs = observed_interval_h(times)
    use = obs or interval_h
    return {"n": len(rates), "interval_h_config": interval_h, "interval_h_observed": obs,
            "apr_pct": _apr(rates, use),
            "positive_share": (sum(1 for v in rates if v > 0) / len(rates)) if rates else None}


def binance(sym, interval_h):
    since = int((time.time() - DAYS * 86400) * 1000)
    r = sources._get(f"https://fapi.binance.com/fapi/v1/fundingRate?symbol={sym}USDT&startTime={since}&limit=1000")
    return _summary([float(x["fundingRate"]) for x in r], [int(x["fundingTime"]) for x in r], interval_h)


def bybit(sym, interval_h):
    since = int((time.time() - DAYS * 86400) * 1000)
    r = sources._get(f"https://api.bybit.com/v5/market/funding/history?category=linear&symbol={sym}USDT&startTime={since}&endTime={int(time.time()*1000)}&limit=200")
    lst = r["result"]["list"]
    return _summary([float(x["fundingRate"]) for x in lst], [int(x["fundingRateTimestamp"]) for x in lst], interval_h)


def for_item(item, iv):
    """iv は scout.intervals.Intervals。取れない取引所は None。"""
    sym = item["symbol"].upper()
    out = {"days": DAYS}
    for name, fn, ivf in [("binance", binance, lambda: iv.binance.get(f"{sym}USDT", 8)),
                          ("bybit", bybit, lambda: iv.bybit.get(f"{sym}USDT"))]:
        try:
            h = ivf()
            out[name] = fn(sym, h) if h else None
        except Exception as e:
            out[name] = {"error": repr(e)[:120]}
    return out
