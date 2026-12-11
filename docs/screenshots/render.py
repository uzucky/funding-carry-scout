"""Render README screenshots from the demo output in out/ (no numbers are typed by hand).

Each shot takes a line range of a generated file, converts the small Markdown subset
used by scout/memo.py (headings, blockquotes, lists, tables, emphasis lines, code-ish
prompt text) to HTML, and screenshots it with headless Google Chrome.

Usage:
    python3 docs/screenshots/render.py            # writes docs/screenshots/*.png
    python3 docs/screenshots/render.py --html     # also keeps the .html files

Only the Python standard library and a local Chrome are needed.
"""
from __future__ import annotations

import argparse
import html
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = Path(__file__).resolve().parent
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
STAMP = "2026-12-10T180634"
MEMO = ROOT / "out" / f"memo-{STAMP}.md"
PROMPT = ROOT / "out" / f"agent-prompt-{STAMP}.md"
WIDTH = 1400


def find_line(lines: list[str], pattern: str, start: int = 0) -> int:
    for i in range(start, len(lines)):
        if re.search(pattern, lines[i]):
            return i
    raise ValueError(f"pattern not found: {pattern}")


def inline(text: str) -> str:
    t = html.escape(text)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    # Markdown links (the attribution lines): show the link text underlined, as a reader of the .md would see it
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', t)
    return t


def md_to_html(lines: list[str]) -> str:
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i].rstrip("\n")
        if not line.strip():
            i += 1
            continue
        if line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            head, body = rows[0], [r for r in rows[1:] if not set("".join(r)) <= set("-: ")]
            out.append("<table><thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr></thead><tbody>")
            for r in body:
                cls = {"candidate": "cand", "watch": "watch", "exclude": "excl"}.get(r[0], "")
                out.append(f'<tr class="{cls}">' + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>")
            out.append("</tbody></table>")
            continue
        if line.startswith("- "):
            out.append("<ul>")
            while i < len(lines) and lines[i].startswith("- "):
                out.append(f"<li>{inline(lines[i][2:].rstrip())}</li>")
                i += 1
            out.append("</ul>")
            continue
        m = re.match(r"(#{1,3}) (.*)", line)
        if m:
            n = len(m.group(1))
            out.append(f"<h{n}>{inline(m.group(2))}</h{n}>")
        elif line.startswith("> "):
            out.append(f"<blockquote>{inline(line[2:])}</blockquote>")
        elif line.startswith("_") and line.endswith("_"):
            out.append(f'<p class="note">{inline(line[1:-1])}</p>')
        else:
            out.append(f"<p>{inline(line)}</p>")
        i += 1
    return "\n".join(out)


CSS = """
body{font-family:-apple-system,'Hiragino Sans','Helvetica Neue',sans-serif;margin:0;padding:28px 36px;
 background:#fff;color:#1f2328;font-size:15px;line-height:1.55;width:%dpx;box-sizing:border-box}
h1{font-size:24px;margin:0 0 14px} h2{font-size:20px;border-bottom:1px solid #d0d7de;padding-bottom:4px}
h3{font-size:17px;margin:4px 0 8px}
blockquote{margin:8px 0;padding:6px 14px;border-left:4px solid #d0d7de;color:#57606a;background:#f6f8fa}
ul{margin:8px 0;padding-left:22px} li{margin:3px 0;overflow-wrap:anywhere}
table{border-collapse:collapse;font-size:12.5px;margin:6px 0}
th,td{border:1px solid #d0d7de;padding:4px 7px;vertical-align:top} th{background:#f6f8fa;white-space:nowrap}
tr.cand td:first-child{background:#dafbe1;font-weight:600} tr.watch td:first-child{background:#fff8c5}
tr.excl td:first-child{background:#ffebe9}
td:first-child,td:nth-child(2){white-space:nowrap}
p.note{font-style:italic;color:#57606a;font-size:13px}
pre{white-space:pre-wrap;font-family:Menlo,monospace;font-size:13px;background:#f6f8fa;padding:14px;
 border-radius:6px;margin:0}
.cap{font-size:12px;color:#8c959f;margin-top:10px}
""" % WIDTH


def page(body: str, caption: str) -> str:
    return (f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head>'
            f'<body>{body}<div class="cap">{html.escape(caption)}</div></body></html>')


def shots() -> list[tuple[str, str]]:
    memo = MEMO.read_text(encoding="utf-8").splitlines()
    prompt = PROMPT.read_text(encoding="utf-8").splitlines()
    rel_memo = MEMO.relative_to(ROOT)
    rel_prompt = PROMPT.relative_to(ROOT)

    t0 = find_line(memo, r"^\| Class")
    t_end = t0
    while t_end < len(memo) and memo[t_end].startswith("|"):
        t_end += 1
    n_rows = t_end - t0 - 2
    keep = 12
    note = find_line(memo, r"^_Data provided by", t_end)

    z0 = find_line(memo, r"^### ZEREBRO")
    z1 = find_line(memo, r"^### ", z0 + 1)

    p_user = find_line(prompt, r"^# user")
    p_json = find_line(prompt, r"^\{", p_user)

    res = [
        ("01-memo-summary", page(md_to_html(memo[:t0]),
                                 f"{rel_memo}, lines 1-{t0} (unedited)")),
        ("02-memo-table", page(md_to_html(memo[t0:t0 + 2 + keep] + [""] + [memo[note]]),
                               f"{rel_memo}: first {keep} of {n_rows} table rows, and the source note under the table (unedited)")),
        ("03-token-section", page(md_to_html(memo[z0:z1]),
                                  f"{rel_memo}, lines {z0 + 1}-{z1} (unedited)")),
        ("04-agent-prompt", page("<pre>" + html.escape("\n".join(prompt[:p_json + 3])) + "\n …</pre>",
                                 f"{rel_prompt}, lines 1-{p_json + 3} of {len(prompt)} (unedited; the Claude API is not called by default)")),
    ]
    return res


def chrome(args: list[str]) -> str:
    r = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                        "--force-device-scale-factor=1", *args],
                       capture_output=True, text=True, timeout=120)
    return r.stdout


def measure(html_path: Path) -> int:
    probe = html_path.with_suffix(".probe.html")
    src = html_path.read_text(encoding="utf-8").replace(
        "</body>", "<script>document.title='H='+Math.ceil(document.body.getBoundingClientRect().bottom)</script></body>")
    probe.write_text(src, encoding="utf-8")
    dom = chrome([f"--window-size={WIDTH},800", "--dump-dom", probe.as_uri()])
    probe.unlink()
    m = re.search(r"<title>H=(\d+)</title>", dom)
    return int(m.group(1)) + 24 if m else 1200


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--html", action="store_true", help="keep the generated HTML next to the PNGs")
    a = ap.parse_args()
    if not Path(CHROME).exists():
        print("Google Chrome not found:", CHROME, file=sys.stderr)
        return 1
    with tempfile.TemporaryDirectory() as tmp:
        for name, doc in shots():
            hp = (OUT_DIR if a.html else Path(tmp)) / f"{name}.html"
            hp.write_text(doc, encoding="utf-8")
            h = measure(hp)
            png = OUT_DIR / f"{name}.png"
            chrome([f"--window-size={WIDTH},{h}", f"--screenshot={png}", hp.as_uri()])
            print(png.relative_to(ROOT), f"{WIDTH}x{h}", "ok" if png.exists() else "MISSING")
    return 0


if __name__ == "__main__":
    sys.exit(main())
