"""メモをウェブのページ（HTML 1枚、外部の JS・CSS・フォントなし）で書く。売買の勧めではない。
使い方：python3 scout/html_view.py [data/step2-*.json]（省くと一番新しい物）→ out/memo-<stamp>.html
判定と数は scout/memo.py の関数をそのまま使う（メモの Markdown と同じ文字になる）。ここで計算し直さない。"""
import html
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scout import memo  # noqa: E402

CLASS_LABEL = {"candidate": "Candidate", "watch": "Watch", "exclude": "Exclude"}
_LINK = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)")
_URL = re.compile(r"(https?://[^\s)]+)")


def md_links(text):
    """メモの文の Markdown のリンクを <a> にする（ほかは HTML の文字として逃がす）。"""
    out, pos = [], 0
    for m in _LINK.finditer(text):
        out.append(html.escape(text[pos:m.start()]))
        out.append(f'<a href="{html.escape(m.group(2))}">{html.escape(m.group(1))}</a>')
        pos = m.end()
    out.append(html.escape(text[pos:]))
    return "".join(out)


def linkify(text):
    """文の中の URL をリンクにする。"""
    parts = _URL.split(text)
    return "".join(f'<a href="{html.escape(p)}">{html.escape(p)}</a>' if i % 2 else html.escape(p)
                   for i, p in enumerate(parts))


ATTR_CG = memo.CG.replace("[CoinGecko](https://www.coingecko.com)", '<a href="https://www.coingecko.com">CoinGecko</a>')
ATTR_GT = memo.GT.replace("[GeckoTerminal](https://www.geckoterminal.com)", '<a href="https://www.geckoterminal.com">GeckoTerminal</a>')


def attribution_bar(extra=""):
    return f'<div class="attr">{ATTR_CG}<span class="sep">·</span>{ATTR_GT}{extra}</div>'


def _num(v, default=-1e18):
    return default if v is None else v


def sort_keys(k, it):
    """並べ替えのための値（表の列の順）。表に出す文字は memo.table_cells の物。"""
    f, o = it["funding"], it["onchain"]
    return [memo.ORDER[k], it["symbol"], _num(f.get("apr_oi_weighted_known_pct")), _num(f.get("apr_median_known_pct")),
            f.get("apr_coverage_oi_share", 0), f["n_exchanges"], f["total_oi_usd"], o.get("liquidity_top3_usd") or 0,
            _num(o.get("gt_score")), None]


def detail_html(d, k, why, it):
    items = []
    for line in memo.token_lines(d, k, why, it):
        label, _, rest = line.partition(": ")
        qual = ""
        if " (" in label and label.endswith(")"):  # 見出しの括弧書きは値の側に小さく出す（文字は同じ）
            label, _, q = label.partition(" (")
            qual = f'<span class="q">({html.escape(q)}</span> '
        assumptions = ""
        if label.startswith("Cost estimate") and ". Assumptions: " in rest:
            rest, _, a = rest.partition(". Assumptions: ")
            rest += "."
            assumptions = f'<div class="assume">Assumptions: {linkify(a)}</div>'
        items.append(f'<dt>{html.escape(label)}</dt><dd>{qual}{linkify(rest)}{assumptions}</dd>')
    addr = it.get("solana_address")
    if addr:  # 公開の GeckoTerminal のページ（鍵なしで開ける。API の URL は鍵が要る）
        pub = f"https://www.geckoterminal.com/solana/tokens/{addr}"
        items.append(f'<dt>View on GeckoTerminal</dt><dd><a href="{html.escape(pub)}">{html.escape(pub)}</a></dd>')
    reasons = "".join(f"<li>{html.escape(w)}</li>" for w in why)
    note = ("" if k != "exclude" else
            '<p class="muted">The Markdown memo has no source section for excluded tokens; these lines use the same functions.</p>')
    return (f'<div class="detail-grid"><div><h4>Why {html.escape(k)}</h4><ul class="reasons">{reasons}</ul>{note}</div>'
            f'<dl>{"".join(items)}</dl></div>')


def build(path=None):
    d, rows = memo.load(path)
    count, n_neg = memo.counts(rows)
    summary = memo.summary_lines(d, rows)
    run_info = [s for s in summary if s.split(":")[0] in ("Settings", "Sources", "Outliers")]

    cards = [("candidate", count["candidate"], "Candidate", "passed every check: APR actually paid, liquidity, exchanges, holders, safety"),
             ("watch", count["watch"], "Watch", "passed safety; at least one other check fell short (see Reasons)"),
             ("exclude", count["exclude"], "Exclude", "failed a safety check, GT score, or DEX liquidity under $100,000"),
             ("neg", n_neg, "Negative funding", "of the watch tokens; the reverse trade is not covered"),
             ("plain", len(rows), "Universe", "tokens with Solana DEX spot and a perpetual future")]
    cards_html = "".join(
        f'<div class="card {c}" data-count="{c}"><div class="n">{n}</div><div class="t">{html.escape(t)}</div>'
        f'<div class="s">{html.escape(s)}</div></div>' for c, n, t, s in cards)

    head = "".join(f'<th data-col="{i}" class="{"num" if 2 <= i <= 8 else ""}"><span>{html.escape(h)}</span></th>'
                   for i, h in enumerate(memo.TABLE_HEAD))
    bodies = []
    for (k, why), it in rows:
        cells = memo.table_cells(k, why, it)
        keys = sort_keys(k, it)
        tds = []
        for i, (c, key) in enumerate(zip(cells, keys)):
            attr = "" if key is None else f' data-v="{html.escape(str(key))}"'
            if i == 0:
                inner = f'<span class="badge {k}">{html.escape(CLASS_LABEL[k])}</span>'
                tds.append(f'<td class="cls"{attr} data-text="{html.escape(c)}">{inner}</td>')
            elif i == 1:
                tds.append(f'<td class="tok"{attr}><button class="tg" aria-expanded="false">'
                           f'<span class="car">▸</span>{html.escape(c)}</button><div class="nm">{html.escape(it["name"])}</div></td>')
            elif i == 9:
                tds.append(f'<td class="why">{html.escape(c)}</td>')
            else:
                tds.append(f'<td class="num"{attr}>{html.escape(c)}</td>')
        bodies.append(f'<tbody class="row {k}" data-class="{k}" data-symbol="{html.escape(it["symbol"])}">'
                      f'<tr class="main">{"".join(tds)}</tr>'
                      f'<tr class="detail" hidden><td colspan="{len(cells)}">{detail_html(d, k, why, it)}</td></tr></tbody>')

    dropped = memo.dropped_pool_items([it for _, it in rows])
    dropped_html = ""
    if dropped:
        lis = "".join(f"<li>{html.escape(x)}</li>" for x in dropped)
        dropped_html = (f'<section><h2>{html.escape(memo.DROPPED_TITLE)}</h2>'
                        f'<p class="muted">{len(dropped)} pools whose own price for the token was far from the CoinGecko price were left out of the DEX liquidity total.</p>'
                        f'<ul class="dropped">{lis}</ul>{attribution_bar()}</section>')

    filters = "".join(
        f'<button class="f{" on" if v == "all" else ""}" data-f="{v}">{html.escape(t)} <span>{n}</span></button>'
        for v, t, n in [("all", "All", len(rows)), ("candidate", "Candidate", count["candidate"]),
                        ("watch", "Watch", count["watch"]), ("exclude", "Exclude", count["exclude"])])

    title = f"Funding Carry Scout memo ({d['fetched_at']})"
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title><style>{CSS}</style></head>
<body>
<header>
  <div class="top"><h1>Funding Carry Scout</h1><div class="stamp">Memo · data fetched {html.escape(d['fetched_at'])}</div></div>
  <p class="sub">Solana tokens with both DEX spot and a perpetual future, triaged for a funding-rate carry (buy spot on a Solana DEX, short the perp).</p>
  <div class="warn"><b>Not trade advice.</b> This is a triage to decide what to research first. Funding rates are what exchanges pay, and they change.</div>
</header>
<section class="cards">{cards_html}</section>
<section class="run">
  <div class="k">CoinGecko API key</div><div>{html.escape(memo.key_label(d['key']))}</div>
  {"".join(f'<div class="k">{html.escape(s.split(": ", 1)[0])}</div><div>{linkify(s.split(": ", 1)[1])}</div>' for s in run_info)}
</section>
{attribution_bar()}
<section class="tablewrap">
  <div class="bar"><div class="filters" role="group" aria-label="Filter by class">{filters}</div>
  <div class="hint">Click a column header to sort · click a token for sources, 7-day history, cost estimate and safety</div></div>
  <table id="t"><thead><tr>{head}</tr></thead>{"".join(bodies)}</table>
  <p class="note">{md_links(memo.TABLE_NOTE)}</p>
  {attribution_bar()}
</section>
{dropped_html}
<section><h2>Sources</h2><p class="src">{md_links(memo.ATTRIBUTION)}</p></section>
<footer>{attribution_bar(' <span class="sep">·</span><span class="na">Not trade advice</span>')}</footer>
<script>{JS}</script>
</body></html>
"""


CSS = """
:root{--fg:#1d2433;--mut:#5b6475;--line:#e3e7ee;--bg:#f6f7fb;--card:#fff;--acc:#2f5bd3;
 --c-bg:#dcf5e5;--c-fg:#11643a;--w-bg:#fdf1cf;--w-fg:#7a5200;--x-bg:#fde3e3;--x-fg:#a1262b}
*{box-sizing:border-box}
body{margin:0;font:15px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;
 color:var(--fg);background:var(--bg);padding:28px 40px 72px}
a{color:var(--acc);text-decoration:none} a:hover{text-decoration:underline}
header .top{display:flex;align-items:baseline;gap:16px;flex-wrap:wrap}
h1{font-size:28px;margin:0;letter-spacing:-.01em} .stamp{color:var(--mut);font-size:14px}
.sub{margin:6px 0 12px;color:var(--mut)}
.warn{background:#fff;border:1px solid var(--line);border-left:4px solid #d9822b;border-radius:8px;padding:9px 14px;font-size:14px}
.cards{display:grid;grid-template-columns:repeat(5,1fr);gap:14px;margin:18px 0 14px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px;border-top:4px solid #c5ccd8}
.card .n{font-size:32px;font-weight:700;line-height:1.1} .card .t{font-weight:600;margin-top:2px}
.card .s{color:var(--mut);font-size:12.5px;margin-top:2px}
.card.candidate{border-top-color:#2e9e5b} .card.candidate .n{color:var(--c-fg)}
.card.watch{border-top-color:#d9a400} .card.watch .n{color:var(--w-fg)}
.card.exclude{border-top-color:#d64545} .card.exclude .n{color:var(--x-fg)}
.card.neg{border-top-color:#7a5af5}
.run{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 14px;font-size:13px;color:#39414f;
 display:grid;grid-template-columns:150px 1fr;gap:4px 12px;overflow-wrap:anywhere}
.run .k{font-weight:600;color:var(--fg)}
.attr{font-size:13px;color:var(--mut);margin:8px 2px} .attr .sep{margin:0 8px;color:#aab}
.tablewrap{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px 6px;margin-top:14px}
.bar{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:10px}
.filters{display:flex;gap:6px}
.f{border:1px solid var(--line);background:#fff;border-radius:999px;padding:5px 12px;font:inherit;font-size:13.5px;cursor:pointer;color:var(--fg)}
.f span{color:var(--mut);margin-left:3px} .f.on{background:var(--fg);color:#fff;border-color:var(--fg)} .f.on span{color:#cfd5e1}
.hint{color:var(--mut);font-size:12.5px}
table{width:100%;border-collapse:collapse;font-size:13.5px}
th{position:sticky;top:0;background:#fafbfd;text-align:left;font-weight:600;font-size:12px;color:#3b4352;
 border-bottom:2px solid var(--line);padding:8px 8px;cursor:pointer;user-select:none;vertical-align:bottom}
th.num{text-align:right;min-width:84px} th:hover{color:var(--acc)}
th[aria-sort=ascending] span::after{content:" ▲";font-size:10px} th[aria-sort=descending] span::after{content:" ▼";font-size:10px}
td{padding:6px 8px;border-bottom:1px solid var(--line);vertical-align:top}
td.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
td.why{color:#454d5c;font-size:12.5px;width:36%;line-height:1.4}
tbody.row:hover tr.main{background:#f7f9fe}
.badge{display:inline-block;padding:2px 9px;border-radius:999px;font-size:12px;font-weight:700;letter-spacing:.01em}
.badge.candidate{background:var(--c-bg);color:var(--c-fg)} .badge.watch{background:var(--w-bg);color:var(--w-fg)}
.badge.exclude{background:var(--x-bg);color:var(--x-fg)}
.tg{border:0;background:none;font:inherit;font-weight:700;color:var(--fg);cursor:pointer;padding:0;white-space:nowrap}
td.tok{white-space:nowrap}
.q{color:var(--mut);font-size:12.5px}
.tg .car{display:inline-block;width:14px;color:#8a93a3;transition:transform .15s} .tg[aria-expanded=true] .car{transform:rotate(90deg)}
.tok .nm{color:var(--mut);font-size:12px;margin-left:14px}
tr.detail td{background:#fbfcfe;padding:12px 16px 16px}
.detail-grid{display:grid;grid-template-columns:260px 1fr;gap:20px}
.detail-grid h4{margin:0 0 6px;font-size:13px} .reasons{margin:0;padding-left:18px;font-size:13px}
dl{margin:0;display:grid;grid-template-columns:150px 1fr;gap:6px 12px;font-size:13px}
dt{font-weight:600;color:#3b4352} dd{margin:0;overflow-wrap:anywhere}
.assume{color:var(--mut);font-size:12.5px;margin-top:3px}
.muted{color:var(--mut);font-size:13px} .note{color:var(--mut);font-size:12.5px;font-style:italic;margin:10px 2px 0}
section h2{font-size:19px;margin:26px 0 8px}
.dropped{font-size:13px;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 14px 10px 30px;margin:0}
.dropped li{margin:2px 0} .src{font-size:13.5px}
footer{position:fixed;left:0;right:0;bottom:0;background:rgba(255,255,255,.96);border-top:1px solid var(--line);padding:0 40px;
 box-shadow:0 -2px 8px rgba(20,30,50,.05)}
footer .attr{margin:9px 0} footer .na{font-weight:600;color:#9a5a12}
@media (max-width:900px){body{padding:16px 14px 90px}.cards{grid-template-columns:repeat(2,1fr)}
 .detail-grid,dl{grid-template-columns:1fr}.tablewrap{overflow-x:auto}}
"""

JS = """
(function(){
  var t=document.getElementById('t'), ths=t.tHead.rows[0].cells, dir={};
  function rows(){return Array.prototype.slice.call(t.tBodies);}
  Array.prototype.forEach.call(ths,function(th){
    var col=+th.dataset.col; if(col===9){th.style.cursor='default';return;}
    th.addEventListener('click',function(){
      var asc = dir[col]===undefined ? (col<=1) : !dir[col]; dir={}; dir[col]=asc;
      Array.prototype.forEach.call(ths,function(h){h.removeAttribute('aria-sort');});
      th.setAttribute('aria-sort',asc?'ascending':'descending');
      var rs=rows(); rs.sort(function(a,b){
        var x=a.rows[0].cells[col].dataset.v, y=b.rows[0].cells[col].dataset.v;
        var nx=parseFloat(x), ny=parseFloat(y), r;
        r = (col===1) ? x.localeCompare(y) : nx-ny;
        return asc?r:-r;});
      rs.forEach(function(b){t.appendChild(b);});
    });
  });
  document.querySelectorAll('.f').forEach(function(b){
    b.addEventListener('click',function(){
      document.querySelectorAll('.f').forEach(function(x){x.classList.remove('on');});
      b.classList.add('on'); var f=b.dataset.f;
      rows().forEach(function(r){r.hidden = !(f==='all'||r.dataset.class===f);});
    });
  });
  t.addEventListener('click',function(e){
    var g=e.target.closest('.tg'); if(!g) return;
    var d=g.closest('tbody').rows[1], open=d.hidden; d.hidden=!open; g.setAttribute('aria-expanded',open);
  });
})();
"""


def out_path(path):
    return "out/memo-" + os.path.basename(path).replace("step2-", "").replace(".json", ".html")


def main():
    import glob
    path = sys.argv[1] if len(sys.argv) > 1 else sorted(glob.glob("data/step2-*.json"))[-1]
    doc = build(path)
    os.makedirs("out", exist_ok=True)
    out = out_path(path)
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(doc)
    print(out)


if __name__ == "__main__":
    main()
