"""データの取り口（標準ライブラリだけ）。キーは環境変数からだけ読む。"""
import json
import os
import time
import urllib.parse
import urllib.request

UA = {"User-Agent": "funding-carry-scout/0.1"}


def _get(url, headers=None, tries=5):
    """429（回数の上限）のときは待って取り直す。鍵なしの公開 API は1分あたりの回数が少ない。"""
    import urllib.error
    for i in range(tries):
        req = urllib.request.Request(url, headers={**UA, **(headers or {})})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or i == tries - 1:
                raise
            wait = int(e.headers.get("Retry-After") or 0) or (20 if e.code == 429 else 5) * (i + 1)
            time.sleep(min(wait, 90))


def coingecko(path, params=None):
    """CoinGecko を呼ぶ。COINGECKO_API_KEY が無ければ鍵なし（Keyless）の公開 API を使う。"""
    key = _valid_key()
    plan = _plan()
    if key and plan == "pro":
        base, headers = "https://pro-api.coingecko.com/api/v3", {"x-cg-pro-api-key": key}
    elif key:
        base, headers = "https://api.coingecko.com/api/v3", {"x-cg-demo-api-key": key}
    else:
        base, headers = "https://api.coingecko.com/api/v3", {}
    q = ("?" + urllib.parse.urlencode(params)) if params else ""
    return _get(base + path + q, headers)


def _valid_key():
    """鍵の形（英数字と記号だけ）を満たすときだけ返す。仮の文字が入っていたら使わない。"""
    v = os.environ.get("COINGECKO_API_KEY", "").strip()
    return v if v and v.isascii() and " " not in v else ""


_PLAN = None


def _plan():
    """COINGECKO_PLAN が demo / pro ならそれを使う。auto（既定）なら pro の /ping で確かめて決める。"""
    global _PLAN
    if _PLAN:
        return _PLAN
    v = os.environ.get("COINGECKO_PLAN", "auto").strip()
    if v in ("demo", "pro"):
        _PLAN = v
    elif not _valid_key():
        _PLAN = "keyless"
    else:
        try:
            _get("https://pro-api.coingecko.com/api/v3/ping", {"x-cg-pro-api-key": _valid_key()}, tries=1)
            _PLAN = "pro"
        except Exception:
            _PLAN = "demo"
    return _PLAN


def key_status():
    """鍵の有無だけを返す（値は出さない）。"""
    raw = os.environ.get("COINGECKO_API_KEY", "").strip()
    if not raw:
        return "none (runs on the public API without a key)"
    if not _valid_key():
        return "present but not key-shaped (likely a placeholder; runs on the public API without a key)"
    return f"set ({_plan()})"


def mexc_funding(symbol):
    """MEXC 先物の公開 API。fundingRate は割合（0.0001 = 0.01%）、collectCycle は時間。"""
    d = _get(f"https://contract.mexc.com/api/v1/contract/funding_rate/{symbol}")
    if not d.get("success"):
        raise RuntimeError(f"MEXC error: {d}")
    return d["data"]


def now_iso():
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def onchain_base():
    """鍵があれば CoinGecko の onchain（/onchain）、無ければ GeckoTerminal の公開 API（同じパス）。"""
    key = _valid_key()
    plan = _plan()
    if key and plan == "pro":
        return "https://pro-api.coingecko.com/api/v3/onchain"
    if key:
        return "https://api.coingecko.com/api/v3/onchain"
    return "https://api.geckoterminal.com/api/v2"


def onchain(path, params=None):
    key = _valid_key()
    plan = _plan()
    headers = {}
    if key:
        headers = {"x-cg-pro-api-key": key} if plan == "pro" else {"x-cg-demo-api-key": key}
    q = ("?" + urllib.parse.urlencode(params)) if params else ""
    return _get(onchain_base() + path + q, headers)
