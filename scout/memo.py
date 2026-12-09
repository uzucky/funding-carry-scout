"""第4段：step2 の結果を判定し、出典つきのメモ（Markdown）を書く。売買の勧めではない。
使い方：python3 scout/memo.py [data/step2-*.json]（省くと一番新しい物）"""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scout.judge import annualized_pct, judge  # noqa: E402
from scout import costs  # noqa: E402

ORDER = {"候補": 0, "様子見": 1, "除外": 2}


def _cost_line(it, why):
    """候補・様子見の銘柄に、往復の費用と、元が取れるまでの日数の見込みを書く（仮の値。scout/costs.py）。"""
    hv = [v for k, v in (it.get("history") or {}).items() if isinstance(v, dict) and v.get("apr_pct") is not None]
    apr = max((v["apr_pct"] for v in hv), default=None)
    liq = (it.get("onchain") or {}).get("liquidity_top_pool_usd")
    if apr is None or not liq:
        return "- 費用の見込み：年率の履歴か流動性が無く、出していない"
    parts = []
    for n in (1_000, 10_000):
        c = costs.round_trip_cost_frac(n, liq)
        d = costs.breakeven_days(n, liq, apr)
        parts.append(f"${n:,}：往復 {c*100:.2f}%・元が取れるまで約 {d:.0f} 日" if d else f"${n:,}：往復 {c*100:.2f}%")
    return f"- 費用の見込み（仮の値、一番良い取引所の過去7日の年率 {apr:+.1f}% が続くと仮定）：" + "／".join(parts)


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else sorted(glob.glob("data/step2-*.json"))[-1]
    d = json.load(open(path))
    rows = [(judge(it), it) for it in d["items"] if "onchain" in it]
    def _cons(f):
        a, b = f.get("apr_oi_weighted_known_pct"), f.get("apr_median_known_pct")
        return min(a, b) if a is not None and b is not None else -999
    rows.sort(key=lambda r: (ORDER[r[0][0]], -_cons(r[1]["funding"])))
    count = {k: sum(1 for (kk, _), _ in rows if kk == k) for k in ORDER}
    L = [f"# Funding Carry Scout メモ（{d['fetched_at']}）", "",
         "> 売買の勧めではありません。調べる順番を決めるための仕分けです。資金調達率は取引所の払いの率で、変わります。", "",
         f"- 対象：{len(rows)} 銘柄（Solana の DEX に現物があり、無期限先物もある物。無期限の建玉の大きい順）",
         f"- 結果：候補 {count['候補']}・様子見 {count['様子見']}・除外 {count['除外']}",
         f"- 鍵：{d['key']}",
         f"- 出典：資金調達率＝{d['sources']['funding']}（単位は %/回。取引所ごとの間隔で年率に直した。間隔が分からない市場は年率から外した。NOTES.md）、"
         f"候補の銘柄＝{d['sources']['candidates']}、Solana 側＝{d['sources']['onchain']}（token info・top pools）",
         f"- 外れ値：|funding_rate| ≥ {d['outlier_abs_pct']}% の行は除いた", "",
         "| 区分 | 銘柄 | 年率 建玉加重 | 年率 中央値 | 間隔が分かった建玉の割合 | 取引所 | 建玉 | DEX 流動性（上位3） | GT 点数 | 理由 |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for (k, why), it in rows:
        f, o = it["funding"], it["onchain"]
        fa = lambda v: "" if v is None else f"{v:+.1f}%"  # noqa: E731
        L.append(f"| {k} | {it['symbol']} | {fa(f.get('apr_oi_weighted_known_pct'))} | {fa(f.get('apr_median_known_pct'))} | {f.get('apr_coverage_oi_share', 0):.0%} | "
                 f"{f['n_exchanges']} | ${f['total_oi_usd']/1e6:,.0f}M | ${(o.get('liquidity_top3_usd') or 0)/1e6:,.2f}M | "
                 f"{'' if o.get('gt_score') is None else round(o['gt_score'])} | {'／'.join(why)} |")
    L += ["", "## 銘柄ごとの出典", ""]
    for (k, why), it in rows:
        if k == "除外":
            continue
        f, o = it["funding"], it["onchain"]
        L += [f"### {it['symbol']}（{it['name']}）— {k}",
              f"- 資金調達率：CoinGecko /derivatives?coin_ids={it['coin_id']}。建玉が最大の {f['top_oi_market']} {f['top_oi_symbol']} は {f['top_oi_rate_pct']:+.4f}%",
              f"- Solana の住所：{it['solana_address']}（{d['sources']['onchain']}/networks/solana/tokens/{it['solana_address']}/info）",
              f"- 一番大きいプール：{o.get('top_pool')}／プール数 {o.get('n_pools')}／DEX の24時間出来高 ${(o.get('dex_volume_24h_usd') or 0)/1e6:,.2f}M",
              "- 過去7日の年率（実際に払われた率）：" + ("・".join(f"{k} {v['apr_pct']:+.1f}%（{v['n']}回、正 {v['positive_share']:.0%}）" for k, v in (it.get("history") or {}).items() if isinstance(v, dict) and v.get("apr_pct") is not None) or "見ていない"),
              _cost_line(it, why),
              f"- 安全性：mint {o.get('mint_authority')}・freeze {o.get('freeze_authority')}・honeypot {o.get('is_honeypot')}・上位10の保有 {o.get('top10_pct')}%", ""]
    os.makedirs("out", exist_ok=True)
    out = "out/memo-" + os.path.basename(path).replace("step2-", "").replace(".json", ".md")
    open(out, "w").write("\n".join(L))
    print(out, count)


if __name__ == "__main__":
    main()
