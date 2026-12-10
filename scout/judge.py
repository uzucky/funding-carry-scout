"""第3段：判定（候補／様子見／除外）。売買の指示ではなく、調べる順番を決めるための仕分け。

考え方（キャリー）：資金調達率が正なら、無期限を売る側が払いを受ける。Solana の DEX で現物を買い、
同じ量の無期限を売ると、値動きをおおむね打ち消して払いだけを受ける形になる。負のときは逆向き
（現物を借りて売る）が要り、DEX の現物だけでは組めないので候補にしない。
決まりの数（しきい値）は仮の値。根拠と変え方は NOTES.md に書く。"""

INTERVAL_H_DEFAULT = 8  # 12/9 に主な5取引所で8時間と確かめた。取引所ごとの間隔はまだ使っていない
MIN_CARRY_PCT_PER_8H = 0.01   # 0.01%/8h ≒ 年 10.95%
from scout.config import CONFIG  # noqa: E402

MIN_APR_PCT = CONFIG["min_apr_pct"]  # 年率の下限（既定15%、SCOUT_MIN_APR_PCT で変えられる）。0.01%/8h（年 10.95%）は多くの取引所の「金利の部分」の既定値で、
                              # 12/9 は多くの銘柄がちょうどこの値だった。既定値を超える分を見るため、上に余白を取った（仮の値）
MIN_POSITIVE_SHARE = 0.7      # 過去7日で、正だった回の割合の下限
MIN_COVERAGE = 0.3            # 間隔の分かる市場が建玉に占める割合の下限
MIN_LIQ_TOP3_USD = CONFIG["min_liq_usd"]  # DEX の上位3プールの流動性の合計（既定 $1M、SCOUT_MIN_LIQ_USD）
HARD_MIN_LIQ_USD = 100_000
MIN_EXCHANGES = 3
MIN_GT_SCORE = 50
MAX_TOP10_PCT = 90


def annualized_pct(rate_pct_per_period, interval_h=INTERVAL_H_DEFAULT):
    return rate_pct_per_period * (24 / interval_h) * 365


NEG_MARK = "負なので"  # メモが「負の資金調達率」の銘柄を数えるときの目印


def negative_note(apr):
    """年率が負のときに理由へ足す文。負なら払いを受けるのは無期限を買う側で、DEX の現物だけでは組めない。
    逆向き（現物を借りて売り、無期限を買う）は借りる費用・借りられる量を見ていないので扱わない（12/10 弱点3）。"""
    if apr is None or apr >= 0:
        return ""
    s = f"。{NEG_MARK}、払いを受けるのは無期限を買う側。逆向き（現物を借りて売る）は DEX の現物では組めず、扱わない"
    if -apr >= MIN_APR_PCT:
        s += f"（逆向きなら年率 {-apr:.1f}% 相当だが、借りる費用と借りられる量は見ていない）"
    return s


def judge(item):
    """item は step2 の1件。戻り値は (区分, 理由の一覧)。"""
    f = item.get("funding") or {}
    o = item.get("onchain") or {}
    reasons = []
    if not f:
        return "除外", ["無期限の資金調達率が無い"]
    if not o or "error" in o:
        return "様子見", ["Solana 側のデータが取れなかった"]
    # 除外：安全性
    bridged = bool(item.get("other_chains"))
    if o.get("mint_authority") == "yes" and not bridged:
        reasons.append("発行の権限（mint authority）が残っている")
    if o.get("freeze_authority") == "yes":
        reasons.append("凍結の権限（freeze authority）が残っている")
    if o.get("is_honeypot") == "yes":
        reasons.append("売れない罠（honeypot）の判定")
    if (o.get("liquidity_top3_usd") or 0) < HARD_MIN_LIQ_USD:
        reasons.append(f"DEX の流動性が ${HARD_MIN_LIQ_USD:,} 未満")
    if o.get("gt_score") is not None and o["gt_score"] < MIN_GT_SCORE and not bridged:
        reasons.append(f"GeckoTerminal の点数が {MIN_GT_SCORE} 未満")
    if reasons:
        return "除外", reasons
    # 12/9 の取得で、中央値が多くの銘柄でちょうど +0.0050% にそろっていた。Binance などが4時間ごとに
    # 払う銘柄で、8時間と見なすと年率が半分に出ていた（NOTES.md）
    soft = []
    rate, apr, venue = None, None, None
    hist = item.get("history") or {}
    hv = {k: v for k, v in hist.items() if k != "days" and isinstance(v, dict) and v.get("apr_pct") is not None}
    if hv:
        # 12/9 夜の直し2：取引所ごとに払われる率が大きく違った（ZEREBRO の過去7日：Binance +29.9%・Bybit +11.0%）。
        # 組み立ては1か所で行うので、一番良い取引所の「過去7日に実際に払われた率」で判定する
        venue, best = max(hv.items(), key=lambda kv: kv[1]["apr_pct"])
        apr = best["apr_pct"]
        if apr < MIN_APR_PCT:
            soft.append(f"一番良い取引所（{venue}）でも過去{hist.get('days')}日の年率 {apr:+.1f}% が {MIN_APR_PCT:g}% 未満" + negative_note(apr))
        elif (best.get("positive_share") or 0) < MIN_POSITIVE_SHARE:
            soft.append(f"{venue} の過去{hist.get('days')}日で、正だった回が {best['positive_share']:.0%}（{MIN_POSITIVE_SHARE:.0%} 未満）")
    elif "apr_oi_weighted_known_pct" in f:
        # 履歴が無いとき：取引所ごとの間隔で年率に直し、建玉加重と中央値の小さい方（控えめな方）で判定する
        a1, a2 = f.get("apr_oi_weighted_known_pct"), f.get("apr_median_known_pct")
        if a1 is None or a2 is None or f.get("apr_coverage_oi_share", 0) < MIN_COVERAGE:
            soft.append(f"間隔の分かる市場が建玉の {MIN_COVERAGE:.0%} 未満（{f.get('apr_coverage_oi_share', 0):.0%}）で年率を出せない")
        else:
            apr = min(a1, a2)
            if apr < MIN_APR_PCT:
                soft.append(f"年率（控えめな方）{apr:+.1f}% が {MIN_APR_PCT:g}% 未満" + negative_note(apr))
    else:  # 間隔の情報が無い古いデータ：8時間と仮定
        rate = min(f["median_pct"], f["oi_weighted_pct"]) if f.get("oi_weighted_pct") is not None else f["median_pct"]
        apr = annualized_pct(rate)
        if rate < MIN_CARRY_PCT_PER_8H:
            soft.append(f"資金調達率（中央値と建玉加重の小さい方）{rate:+.4f}%/8h（年 {apr:+.1f}%）が {MIN_CARRY_PCT_PER_8H}% 未満" +
                        negative_note(apr))
    if (o.get("liquidity_top3_usd") or 0) < MIN_LIQ_TOP3_USD:
        soft.append(f"DEX の流動性（上位3）が ${MIN_LIQ_TOP3_USD:,.0f} 未満")
    if f.get("n_exchanges", 0) < MIN_EXCHANGES:
        soft.append(f"無期限のある取引所が {MIN_EXCHANGES} か所未満")
    if o.get("top10_pct") and o["top10_pct"] > MAX_TOP10_PCT:
        soft.append(f"上位10の保有が {MAX_TOP10_PCT}% 超")
    if bridged and (o.get("mint_authority") == "yes" or (o.get("gt_score") or 100) < MIN_GT_SCORE):
        soft.append(f"橋渡しの銘柄（ほかに {', '.join(item['other_chains'][:3])} にも住所）。発行の権限・点数は橋の仕組みの物として除外にしない")
    if soft:
        return "様子見", soft
    head = (f"{venue} の過去{hist.get('days')}日の年率 {apr:+.1f}%（実際に払われた率、正の回 {hv[venue]['positive_share']:.0%}）" if venue
            else f"年率（取引所ごとの間隔で直した、建玉加重と中央値の小さい方）{apr:+.1f}%" if rate is None
            else f"資金調達率（中央値と建玉加重の小さい方）{rate:+.4f}%/8h（年 {apr:+.1f}%、8時間ごとと仮定）")
    return "候補", [head,
                   f"DEX 流動性（上位3）${o['liquidity_top3_usd']/1e6:.1f}M", f"取引所 {f['n_exchanges']} か所"]
