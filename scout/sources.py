"""データの取り口（標準ライブラリだけ）。キーは環境変数からだけ読む。"""
import json
import os
import time
import urllib.parse
import urllib.request

UA = {"User-Agent": "funding-carry-scout/0.1"}


def _get(url, headers=None):
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def coingecko(path, params=None):
    """CoinGecko を呼ぶ。COINGECKO_API_KEY が無ければ鍵なし（Keyless）の公開 API を使う。"""
    key = _valid_key()
    plan = os.environ.get("COINGECKO_PLAN", "demo").strip()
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


def key_status():
    """鍵の有無だけを返す（値は出さない）。"""
    raw = os.environ.get("COINGECKO_API_KEY", "").strip()
    if not raw:
        return "なし（鍵なしの公開 API で動かす）"
    if not _valid_key():
        return "あるが鍵の形ではない（仮の文字の見込み。鍵なしの公開 API で動かす）"
    return "あり"


def mexc_funding(symbol):
    """MEXC 先物の公開 API。fundingRate は割合（0.0001 = 0.01%）、collectCycle は時間。"""
    d = _get(f"https://contract.mexc.com/api/v1/contract/funding_rate/{symbol}")
    if not d.get("success"):
        raise RuntimeError(f"MEXC error: {d}")
    return d["data"]


def now_iso():
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")
