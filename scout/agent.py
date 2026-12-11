"""エージェントの層：判定済みのデータ（step2 の JSON と memo）を材料に、Claude が銘柄ごとの説明を書く。
- 既定は「下書きだけ」：Claude に渡す指示文を out/agent-prompt-*.md に書き、API は呼ばない（費用が出ないように）。
- `--run` を付け、環境変数 ANTHROPIC_API_KEY がある時だけ API を呼ぶ。鍵は表示・記録しない。
- 決まり：数字は渡したデータにある物だけを使い、各文に出典（エンドポイント名）を添える。売買を勧めない。"""
import glob
import json
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scout.judge import judge  # noqa: E402
from scout.memo import ATTRIBUTION, cost_summary  # noqa: E402

MODEL = os.environ.get("SCOUT_MODEL", "claude-sonnet-5-5")

SYSTEM = """You are Funding Carry Scout, a research assistant. You explain, for each token, why it was classified as
candidate / watch / exclude for a funding-rate carry (buy spot on a Solana DEX, short the perpetual on one exchange).
Rules: use ONLY numbers present in the JSON you are given; after each claim, cite the source field in brackets
(e.g. [CoinGecko /derivatives], [CoinGecko onchain token info], [Binance fundingRate history]); never recommend
buying or selling; say what would change the classification; if data is missing, say it is missing.
Costs: each token has "cost_estimate" (round-trip cost and breakeven days, with "assumptions"); when you mention cost,
also state its assumptions. Attribution: cite CoinGecko for funding / open interest / token list, and GeckoTerminal
(via CoinGecko API onchain) for DEX liquidity, pools and safety; end the whole answer with the "attribution" line verbatim."""


def build_payload(path):
    d = json.load(open(path))
    rows = []
    for it in d["items"]:
        if "onchain" not in it:
            continue
        k, why = judge(it)
        if k == "exclude":
            continue
        f = {x: it["funding"].get(x) for x in ("n_exchanges", "total_oi_usd", "apr_oi_weighted_known_pct",
                                                "apr_median_known_pct", "apr_coverage_oi_share")}
        rows.append({"symbol": it["symbol"], "class": k, "reasons": why, "funding": f,
                     "history_7d": it.get("history"), "onchain": it["onchain"], "other_chains": it.get("other_chains"),
                     "cost_estimate": cost_summary(it)})
    # 指示文は「候補を先に」と頼むので、並びもそれに合わせる（同じ分類の中は step2 の並びのまま）
    order = {"candidate": 0, "watch": 1}
    rows.sort(key=lambda r: order.get(r["class"], 2))
    return d["fetched_at"], rows


def main():
    path = sorted(glob.glob("data/step2-*.json"))[-1]
    at, rows = build_payload(path)
    user = f"Data fetched at {at}. Write a short note per token (English, 3-5 sentences each), candidates first.\n\n" + \
        json.dumps({"attribution": ATTRIBUTION, "tokens": rows}, ensure_ascii=False, indent=1)
    os.makedirs("out", exist_ok=True)
    stem = os.path.basename(path).replace("step2-", "").replace(".json", "")
    open(f"out/agent-prompt-{stem}.md", "w").write(f"# system\n\n{SYSTEM}\n\n# user\n\n{user}\n")
    print(f"Prompt: out/agent-prompt-{stem}.md ({len(rows)} tokens)")
    if "--run" not in sys.argv:
        print("The API was not called (add --run to call it)")
        return
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        print("ANTHROPIC_API_KEY is not set, so the API is not called")
        return
    body = json.dumps({"model": MODEL, "max_tokens": 4000, "system": SYSTEM,
                       "messages": [{"role": "user", "content": user}]}).encode()
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, headers={
        "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        res = json.loads(r.read().decode())
    text = "".join(c.get("text", "") for c in res.get("content", []))
    open(f"out/agent-notes-{stem}.md", "w").write(text)
    print(f"Notes: out/agent-notes-{stem}.md")


if __name__ == "__main__":
    main()
