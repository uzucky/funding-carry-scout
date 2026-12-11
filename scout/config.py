"""設定：判定のしきい値と費用の前提を、環境変数で変えられるようにする（決定1・2、12/10）。

値は「%」で書く（例：SCOUT_DEX_FEE_PCT=0.25 は 0.25%）。流動性はドル。
書いていない・読めない値は既定を使う（読めないときは警告を標準エラーに出す）。

| 環境変数 | 既定 | 意味 |
|---|---|---|
| SCOUT_MIN_APR_PCT | 15 | 年率の下限（%） |
| SCOUT_MIN_LIQ_USD | 1000000 | DEX の上位3プールの流動性の下限（ドル） |
| SCOUT_DEX_FEE_PCT | 0.25 | DEX の手数料（%、片道） |
| SCOUT_CEX_TAKER_PCT | 0.05 | 先物の手数料（%、片道）。取引所ごとの値が分からないときだけ使う |
| SCOUT_CEX_TAKER_BY_VENUE | （下の既定） | 取引所ごとの先物の手数料（%）。例 "bybit=0.055,hyperliquid=0.045"。書いた取引所だけ既定を上書きする |
"""
import os
import sys

DEFAULTS = {
    "min_apr_pct": 15.0,
    "min_liq_usd": 1_000_000.0,
    "dex_fee_pct": 0.25,
    "cex_taker_pct": 0.05,
    # 公開ページで確かめた値（docs/src/fee-*.md）。Binance は未確認なので入れていない
    "cex_taker_by_venue_pct": {"bybit": 0.055, "hyperliquid": 0.045},
}

_FLOATS = {
    "SCOUT_MIN_APR_PCT": "min_apr_pct",
    "SCOUT_MIN_LIQ_USD": "min_liq_usd",
    "SCOUT_DEX_FEE_PCT": "dex_fee_pct",
    "SCOUT_CEX_TAKER_PCT": "cex_taker_pct",
}


def _warn(msg):
    print(f"[config] {msg}", file=sys.stderr)


def _parse_venues(raw):
    out = {}
    for part in raw.split(","):
        part = part.strip()
        if not part:
            continue
        name, sep, val = part.partition("=")
        try:
            if not sep:
                raise ValueError
            v = float(val)
            if v < 0:
                raise ValueError
            out[name.strip().lower()] = v
        except ValueError:
            _warn(f"SCOUT_CEX_TAKER_BY_VENUE: cannot read \"{part}\", skipped")
    return out


def load(env=None):
    """env（既定は os.environ）から設定を読み、辞書で返す。"""
    env = os.environ if env is None else env
    cfg = dict(DEFAULTS)
    cfg["cex_taker_by_venue_pct"] = dict(DEFAULTS["cex_taker_by_venue_pct"])
    cfg["overridden"] = []
    for name, key in _FLOATS.items():
        raw = (env.get(name) or "").strip()
        if not raw:
            continue
        try:
            v = float(raw)
            if v < 0:
                raise ValueError
        except ValueError:
            _warn(f"{name}={raw!r} cannot be read; using the default {DEFAULTS[key]}")
            continue
        cfg[key] = v
        cfg["overridden"].append(name)
    raw = (env.get("SCOUT_CEX_TAKER_BY_VENUE") or "").strip()
    if raw:
        venues = _parse_venues(raw)
        if venues:
            cfg["cex_taker_by_venue_pct"].update(venues)
            cfg["overridden"].append("SCOUT_CEX_TAKER_BY_VENUE")
    return cfg


CONFIG = load()
