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

ORDER = {"候補": 0, "様子見": 1, "除外": 2}


CG = "Data provided by [CoinGecko](https://www.coingecko.com)"
GT = "On-chain data provided by [GeckoTerminal](https://www.geckoterminal.com)"
# 出典表示の文言は CoinGecko の公式の attribution guide の承認済みの書き方に合わせた
# （https://brand.coingecko.com/resources/attribution-guide 、2026-12-11 に読んだ）。
ATTRIBUTION = (f"{CG}（資金調達率・建玉＝CoinGecko API /derivatives、銘柄の一覧＝/coins/markets・/coins/list）／"
               f"{GT}（CoinGecko API の onchain エンドポイント経由。DEX の流動性・プール・安全性の値）／"
               "過去7日に払われた率：Binance・Bybit の公開 API")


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
        c = costs.round_trip_cost_frac(n, liq, venue)
        d = costs.breakeven_days(n, liq, apr, venue)
        sizes.append({"notional_usd": n, "round_trip_pct": round(c * 100, 2),
                      "breakeven_days": None if d is None else round(d)})
    notes = [costs.assumptions_text(venue)]
    iv = best.get("interval_h_observed")
    if iv:
        notes.append(f"払いの間隔は履歴で {iv} 時間ごと")
    dex = o.get("top_pool_dex")
    kind = costs.pool_kind(dex) if dex else None
    if kind == "集中流動性":
        notes.append(f"一番大きいプール（{dex}）は集中流動性で、滑りは x*y=k の見込みから外れる（向きも分からない）")
    elif dex:
        notes.append(f"一番大きいプール（{dex}）の形は確かめておらず、滑りは x*y=k と見なした")
    else:
        notes.append("プールの形は分からず（古いデータ）、滑りは x*y=k と見なした")
    return {"venue": venue, "apr_7d_pct": round(apr, 1), "sizes": sizes, "assumptions": notes,
            "source": "fees: exchange fee pages / settings; slippage: GeckoTerminal pool reserve (via CoinGecko API onchain)"}


def _cost_line(it, why=None):
    """候補・様子見の銘柄に、往復の費用と、元が取れるまでの日数の見込みを書く（scout/costs.py）。"""
    cs = cost_summary(it)
    if cs is None:
        return "- 費用の見込み：年率の履歴か流動性が無く、出していない"
    parts = [f"${z['notional_usd']:,}：往復 {z['round_trip_pct']:.2f}%・元が取れるまで約 {z['breakeven_days']} 日"
             if z["breakeven_days"] else f"${z['notional_usd']:,}：往復 {z['round_trip_pct']:.2f}%" for z in cs["sizes"]]
    return (f"- 費用の見込み（{cs['venue']} の過去7日の年率 {cs['apr_7d_pct']:+.1f}% が続くと仮定）：" + "／".join(parts) +
            "。" + "。".join(cs["assumptions"]))


def dropped_pool_lines(items):
    """値段のずれで流動性の合計から外したプールの節（scout/pools.py）。無ければ空。"""
    L = []
    for it in items:
        for p in (it.get("onchain") or {}).get("pools_dropped_price") or []:
            L.append(f"- {it['symbol']}：{p['name']}（{p['dex']}）の reserve ${p['reserve_in_usd']/1e6:,.2f}M を外した。"
                     f"プールの中の値段 ${p['price_in_pool_usd']:.4g} が CoinGecko の ${p['ref_price_usd']:.4g} から {p['price_dev_pct']:.0f}% ずれ、"
                     f"24時間出来高 ${p['volume_24h_usd']:,.0f}")
    if not L:
        return []
    return ["## 流動性から外したプール（値段のずれが50%超。GeckoTerminal の値を CoinGecko の値段と照らした）", ""] + L + [""]


def settings_line(cfg=None):
    """メモの冒頭に書く、使った設定の1行（決定1・2）。"""
    cfg = CONFIG if cfg is None else cfg
    venues = "・".join(f"{k} {v*100:.3f}%" for k, v in sorted(costs.CEX_TAKER_BY_VENUE.items()))
    ov = "、".join(cfg.get("overridden") or []) or "なし（すべて既定）"
    return (f"- 設定：年率の下限 {judge_mod.MIN_APR_PCT:g}%・DEX 流動性（上位3）の下限 ${judge_mod.MIN_LIQ_TOP3_USD:,.0f}・"
            f"DEX の手数料 {costs.DEX_FEE*100:.3f}%・先物の手数料 {venues}（ほかの取引所は {costs.CEX_TAKER*100:.3f}%）。"
            f"環境変数で変えた項目：{ov}")


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else sorted(glob.glob("data/step2-*.json"))[-1]
    d = json.load(open(path))
    rows = [(judge(it), it) for it in d["items"] if "onchain" in it]
    def _cons(f):
        a, b = f.get("apr_oi_weighted_known_pct"), f.get("apr_median_known_pct")
        return min(a, b) if a is not None and b is not None else -999
    rows.sort(key=lambda r: (ORDER[r[0][0]], -_cons(r[1]["funding"])))
    count = {k: sum(1 for (kk, _), _ in rows if kk == k) for k in ORDER}
    n_neg = sum(1 for (kk, why), _ in rows if kk == "様子見" and any(judge_mod.NEG_MARK in w for w in why))
    L = [f"# Funding Carry Scout メモ（{d['fetched_at']}）", "",
         "> 売買の勧めではありません。調べる順番を決めるための仕分けです。資金調達率は取引所の払いの率で、変わります。", "",
         f"> {ATTRIBUTION}", "",
         f"- 対象：{len(rows)} 銘柄（Solana の DEX に現物があり、無期限先物もある物。無期限の建玉の大きい順）",
         f"- 結果：候補 {count['候補']}・様子見 {count['様子見']}・除外 {count['除外']}",
         f"- 負の資金調達率：様子見のうち {n_neg} 銘柄（払いを受けるのは無期限を買う側。逆向きは現物を借りる必要があり、このツールでは扱わない）",
         f"- 鍵：{d['key']}",
         settings_line(),
         f"- 出典：資金調達率＝{d['sources']['funding']}（単位は %/回。取引所ごとの間隔で年率に直した。間隔が分からない市場は年率から外した。NOTES.md）、"
         f"候補の銘柄＝{d['sources']['candidates']}、Solana 側＝{d['sources']['onchain']}（token info・top pools）",
         f"- 外れ値：|funding_rate| ≥ {d['outlier_abs_pct']}% の行は除いた", "",
         "| 区分 | 銘柄 | 年率 建玉加重 | 年率 中央値 | 間隔が分かった建玉の割合 | 取引所 | 建玉 | DEX 流動性（上位3） | GT 点数 | 理由 |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    table_note = (f"{CG}（年率・取引所・建玉＝/derivatives）／{GT}（DEX 流動性・GT 点数。CoinGecko API の onchain 経由）")
    for (k, why), it in rows:
        f, o = it["funding"], it["onchain"]
        fa = lambda v: "" if v is None else f"{v:+.1f}%"  # noqa: E731
        L.append(f"| {k} | {it['symbol']} | {fa(f.get('apr_oi_weighted_known_pct'))} | {fa(f.get('apr_median_known_pct'))} | {f.get('apr_coverage_oi_share', 0):.0%} | "
                 f"{f['n_exchanges']} | ${f['total_oi_usd']/1e6:,.0f}M | ${(o.get('liquidity_top3_usd') or 0)/1e6:,.2f}M | "
                 f"{'' if o.get('gt_score') is None else round(o['gt_score'])} | {'／'.join(why)} |")
    L += ["", f"_{table_note}_", ""]
    L += dropped_pool_lines([it for _, it in rows])
    L += ["## 銘柄ごとの出典", ""]
    for (k, why), it in rows:
        if k == "除外":
            continue
        f, o = it["funding"], it["onchain"]
        L += [f"### {it['symbol']}（{it['name']}）— {k}",
              f"- 資金調達率：CoinGecko /derivatives?coin_ids={it['coin_id']}。建玉が最大の {f['top_oi_market']} {f['top_oi_symbol']} は {f['top_oi_rate_pct']:+.4f}%",
              f"- Solana の住所：{it['solana_address']}（GeckoTerminal：{d['sources']['onchain']}/networks/solana/tokens/{it['solana_address']}/info）",
              f"- 一番大きいプール（GeckoTerminal）：{o.get('top_pool')}／プール数 {o.get('n_pools')}／DEX の24時間出来高 ${(o.get('dex_volume_24h_usd') or 0)/1e6:,.2f}M",
              "- 過去7日の年率（実際に払われた率。取引所の公開 API）：" + ("・".join(f"{k} {v['apr_pct']:+.1f}%（{v['n']}回、正 {v['positive_share']:.0%}）" for k, v in (it.get("history") or {}).items() if isinstance(v, dict) and v.get("apr_pct") is not None) or "見ていない"),
              _cost_line(it, why),
              f"- 安全性（GeckoTerminal）：mint {o.get('mint_authority')}・freeze {o.get('freeze_authority')}・honeypot {o.get('is_honeypot')}・上位10の保有 {o.get('top10_pct')}%", ""]
    L += ["---", "", ATTRIBUTION, ""]
    os.makedirs("out", exist_ok=True)
    out = "out/memo-" + os.path.basename(path).replace("step2-", "").replace(".json", ".md")
    open(out, "w").write("\n".join(L))
    print(out, count)


if __name__ == "__main__":
    main()
