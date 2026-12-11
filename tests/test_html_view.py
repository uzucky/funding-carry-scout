"""ウェブのページ（scout/html_view.py）がメモ（Markdown）と同じ数・同じ銘柄・同じ出典表示を出すかのテスト。
デモのデータ（data/step2-2026-12-10T180634.json）から、メモとページを作り直して照らす。ネットにはつながない。"""
import html
import os
import re
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
STAMP = "2026-12-10T180634"
DATA = os.path.join(ROOT, "data", f"step2-{STAMP}.json")
NUM = re.compile(r"[-+]?\$?\d[\d,]*(?:\.\d+)?[%M]?")


class TableRows(HTMLParser):
    """ページの表の各行（<tbody class="row">の1つ目の <tr>）のセルの文字を集める。"""

    def __init__(self):
        super().__init__()
        self.rows, self.cur, self.cell, self.in_main, self.depth = [], None, None, False, 0
        self.counts, self._count_key, self._in_n = {}, None, False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "tbody" and "row" in (a.get("class") or "").split():
            self.cur = {"symbol": a["data-symbol"], "class": a["data-class"], "cells": []}
        elif tag == "tr" and self.cur is not None and a.get("class") == "main":
            self.in_main = True
        elif tag == "td" and self.in_main:
            self.cell = [a.get("data-text")] if a.get("data-text") is not None else []
            self._fixed = a.get("data-text") is not None
        elif tag == "div" and "card" in (a.get("class") or "").split():
            self._count_key = a.get("data-count")
        elif tag == "div" and a.get("class") == "n" and self._count_key:
            self._in_n = True

    def handle_endtag(self, tag):
        if tag == "td" and self.cell is not None:
            txt = "".join(self.cell).replace("▸", "").strip()
            self.cur["cells"].append(txt)
            self.cell = None
        elif tag == "tr" and self.in_main:
            self.in_main = False
        elif tag == "tbody" and self.cur is not None:
            self.rows.append(self.cur)
            self.cur = None
        elif tag == "div" and self._in_n:
            self._in_n = False

    def handle_data(self, data):
        if self.cell is not None and not self._fixed:
            self.cell.append(data)
        if self._in_n:
            self.counts[self._count_key] = int(data.strip())
            self._count_key = None


def md_table(md):
    lines = [x for x in md.splitlines() if x.startswith("| ")]
    head = [c.strip() for c in lines[0].strip().strip("|").split("|")]
    rows = [[c.strip() for c in x.strip()[2:-2].split(" | ")] for x in lines[1:]]
    return head, rows


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


class HtmlViewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as tmp:
            for script in ("scout/memo.py", "scout/html_view.py"):
                subprocess.run([sys.executable, os.path.join(ROOT, script), DATA], cwd=tmp, check=True,
                               capture_output=True, text=True)
            cls.md = read(os.path.join(tmp, "out", f"memo-{STAMP}.md"))
            cls.html = read(os.path.join(tmp, "out", f"memo-{STAMP}.html"))
        p = TableRows()
        p.feed(cls.html)
        cls.page = p
        cls.head, cls.md_rows = md_table(cls.md)

    def test_committed_outputs_match_fresh_run(self):
        # out/ に入れた物が、今のコードで作り直した物と同じか（古いままの見本を出さないため）
        self.assertEqual(read(os.path.join(ROOT, "out", f"memo-{STAMP}.md")), self.md)
        self.assertEqual(read(os.path.join(ROOT, "out", f"memo-{STAMP}.html")), self.html)

    def test_counts_equal_memo(self):
        m = re.search(r"^- Result: candidate (\d+) / watch (\d+) / exclude (\d+)$", self.md, re.M)
        neg = re.search(r"^- Negative funding: (\d+) of the watch tokens", self.md, re.M)
        uni = re.search(r"^- Universe: (\d+) tokens", self.md, re.M)
        want = {"candidate": int(m.group(1)), "watch": int(m.group(2)), "exclude": int(m.group(3)),
                "neg": int(neg.group(1)), "plain": int(uni.group(1))}
        self.assertEqual(self.page.counts, want)
        # 表の行の数も区分ごとに同じ
        got = {k: sum(1 for r in self.page.rows if r["class"] == k) for k in ("candidate", "watch", "exclude")}
        self.assertEqual(got, {k: want[k] for k in got})
        self.assertEqual(len(self.page.rows), len(self.md_rows))
        # 絞り込みのボタンの数
        for k in ("candidate", "watch", "exclude"):
            self.assertRegex(self.html, rf'data-f="{k}">[A-Z][a-z]+ <span>{want[k]}</span>')

    def test_dropped_pools_equal_memo(self):
        sec = self.md.split("## Pools dropped from liquidity", 1)[1].split("\n## ", 1)[0]
        md_items = [x[2:] for x in sec.splitlines() if x.startswith("- ")]
        page_items = [html.unescape(x) for x in re.findall(r"<li>(.*?)</li>", self.html.split('class="dropped"', 1)[1].split("</ul>", 1)[0])]
        self.assertEqual(page_items, md_items)
        self.assertIn(f"{len(md_items)} pools whose own price", self.html)

    def test_attribution_phrases_with_links(self):
        cg = 'Data provided by <a href="https://www.coingecko.com">CoinGecko</a>'
        gt = 'On-chain data provided by <a href="https://www.geckoterminal.com">GeckoTerminal</a>'
        for s in (cg, gt):
            self.assertIn(s, self.html)
            # 表の上・表の下・固定の帯の少なくとも3か所、畳んだ詳しい欄の外に出す
            self.assertGreaterEqual(self.html.count(s), 3)
        footer = self.html[self.html.index("<footer>"):self.html.index("</footer>")]
        self.assertIn(cg, footer)
        self.assertIn(gt, footer)
        table_end = self.html.index("</table>")
        after = self.html[table_end:table_end + 1500]
        self.assertIn(cg, after)
        self.assertIn(gt, after)
        self.assertIn("Not trade advice", self.html)

    def test_every_memo_symbol_in_page(self):
        page_syms = [r["symbol"] for r in self.page.rows]
        self.assertEqual(len(page_syms), len(set(page_syms)))
        for r in self.md_rows:
            self.assertIn(r[1], page_syms)
            self.assertIn(html.escape(r[1]), self.html)

    def test_every_number_in_table_rows_equals_memo(self):
        by_sym = {r["symbol"]: r for r in self.page.rows}
        n_checked = 0
        for md in self.md_rows:
            pg = by_sym[md[1]]
            self.assertEqual(pg["class"], md[0])
            cells = pg["cells"]
            self.assertEqual(len(cells), len(self.head))
            self.assertEqual(cells[0], md[0])
            self.assertTrue(cells[1].startswith(md[1]))
            for i in range(2, len(self.head)):
                page_nums, md_nums = NUM.findall(cells[i]), NUM.findall(md[i])
                self.assertEqual(page_nums, md_nums, f"{md[1]} column {self.head[i]}")
                self.assertEqual(cells[i], md[i], f"{md[1]} column {self.head[i]}")
                n_checked += len(md_nums)
        self.assertGreater(n_checked, 0)

    def test_order_matches_memo(self):
        self.assertEqual([r["symbol"] for r in self.page.rows], [r[1] for r in self.md_rows])

    def test_no_external_assets(self):
        self.assertNotRegex(self.html, r'<script[^>]+src=|<link[^>]+href=|@import|url\(')


if __name__ == "__main__":
    unittest.main()
