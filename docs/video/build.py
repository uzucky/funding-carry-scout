"""Build the DRAFT demo video from docs/demo-script.md and the demo output in out/.

No numbers are typed by hand: every frame is a line range cut from a real file
(README.md, out/memo-*.md, out/agent-prompt-*.md) and the narration / subtitles
are the quoted Narration column of docs/demo-script.md, unchanged.

Steps:
  1. Parse the 8 rows of the script table.
  2. Split each row's narration into subtitle chunks (sentences; long sentences at ", " / ": ").
  3. Synthesize each chunk with macOS `say` (voice VOICE, rate RATE wpm) and measure it with ffprobe.
  4. Render one 1920x1080 PNG per chunk with headless Chrome: the scene excerpt, a caption naming
     the source file and lines, an attribution bar, and the subtitle burned in at the bottom.
     The scene PNG without subtitle is also kept (frames/NN-name.png).
  5. Concatenate audio (each row padded by PAD seconds) and images, mux to H.264 + AAC, and write the .srt.

Usage:
    python3 docs/video/build.py

Needs: macOS `say`, ffmpeg/ffprobe (/opt/homebrew/bin), Google Chrome. No network access.
"""
from __future__ import annotations

import html
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "docs" / "screenshots"))
import render  # noqa: E402  (reuse: find_line, md_to_html, inline, CHROME, STAMP)

FFMPEG = "/opt/homebrew/bin/ffmpeg"
FFPROBE = "/opt/homebrew/bin/ffprobe"
VOICE = "Samantha"
RATE = 150          # words per minute for `say`
PAD = 0.4           # seconds of silence after each script row
W, H = 1920, 1080
MAX_TOTAL = 178.0   # 2:58

SCRIPT = ROOT / "docs" / "demo-script.md"
README = ROOT / "README.md"
MEMO = render.MEMO
PROMPT = render.PROMPT
FRAMES = HERE / "frames"

ATTR_BAR = ("Data provided by <b>CoinGecko</b> &nbsp;·&nbsp; On-chain data provided by <b>GeckoTerminal</b>"
            " (via the CoinGecko API onchain endpoints)")


# ---------- script ----------

def script_rows() -> list[dict]:
    rows = []
    for line in SCRIPT.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\| (\d:\d\d)–(\d:\d\d) \| (.*) \| \"(.*)\" \|$", line)
        if m:
            rows.append({"time": f"{m.group(1)}-{m.group(2)}", "screen": m.group(3), "text": m.group(4)})
    if len(rows) != 8:
        raise SystemExit(f"expected 8 script rows, found {len(rows)}")
    return rows


def chunks(text: str, limit: int = 170) -> list[str]:
    sents = re.split(r"(?<=[.!?])\s+(?=[A-Z])", text)
    out: list[str] = []
    for s in sents:
        while len(s) > limit:
            # split at the last ", " or ": " before the limit
            cut = max(s.rfind(", ", 0, limit), s.rfind(": ", 0, limit))
            if cut < 40:
                break
            out.append(s[:cut + 1])
            s = s[cut + 2:]
        out.append(s)
    assert " ".join(out) == text, "chunking changed the narration text"
    return out


# ---------- scenes (excerpts cut from real files) ----------

def lines_of(p: Path) -> list[str]:
    return p.read_text(encoding="utf-8").splitlines()


def scenes() -> list[dict]:
    readme = lines_of(README)
    memo = lines_of(MEMO)
    prompt = lines_of(PROMPT)
    rm, rmemo, rprompt = README.relative_to(ROOT), MEMO.relative_to(ROOT), PROMPT.relative_to(ROOT)

    # 1. README top: title .. "What it is not" paragraph
    r_end = render.find_line(readme, r"^\*\*What it is not")
    s1 = render.md_to_html(readme[:r_end + 1])

    # 2. Terminal: the commands from README's Quick start code block (no output: no saved run log exists)
    q0 = render.find_line(readme, r"^## Quick start")
    c0 = render.find_line(readme, r"^```", q0) + 1
    c1 = render.find_line(readme, r"^```", c0)
    term = []
    for ln in readme[c0:c1]:
        cls = ' class="hl"' if "step2_universe.py" in ln else ""
        term.append(f'<div{cls}><span class="ps">$</span> {html.escape(ln)}</div>')
    s2 = '<div class="term"><div class="bar"><i></i><i></i><i></i></div>' + "".join(term) + "</div>"

    # 3. Web view top (docs/screenshots/05-web-view.png, rendered from out/memo-*.html by render_web.py):
    #    disclaimer, count cards, settings, attribution, first table rows
    t0 = render.find_line(memo, r"^\| Class")
    web = ROOT / "docs" / "screenshots" / "05-web-view.png"
    s3 = (f'<img src="{web.as_uri()}" style="display:block;height:{CONTENT_H - 20}px;width:100%;'
          f'object-fit:cover;object-position:top center">')

    # 4. "Pools dropped from liquidity" heading + the VIRTUAL lines
    p0 = render.find_line(memo, r"^## Pools dropped from liquidity")
    v = [i for i in range(p0, len(memo)) if memo[i].startswith("- VIRTUAL:")]
    s4 = render.md_to_html([memo[p0]] + [memo[i] for i in v])

    # 5. ZEREBRO section
    z0 = render.find_line(memo, r"^### ZEREBRO")
    z1 = render.find_line(memo, r"^### ", z0 + 1)
    s5 = render.md_to_html(memo[z0:z1])

    # 6. Table header + PNUT and FARTCOIN rows + the source note under the table
    t_end = t0
    while memo[t_end].startswith("|"):
        t_end += 1
    pn = render.find_line(memo, r"^\| \w+ \| PNUT \|", t0)
    fc = render.find_line(memo, r"^\| \w+ \| FARTCOIN \|", t0)
    note = render.find_line(memo, r"^_Data provided by", t_end)
    s6 = render.md_to_html(memo[t0:t0 + 2] + [memo[pn], memo[fc], "", memo[note]])

    # 7. Agent prompt top (same range as screenshot 4)
    p_user = render.find_line(prompt, r"^# user")
    p_json = render.find_line(prompt, r"^\{", p_user)
    s7 = "<pre>" + html.escape("\n".join(prompt[:p_json + 3])) + "\n …</pre>"

    # 8. Attribution card: the Narration text of the last script row, one sentence per line
    last = script_rows()[-1]["text"]
    card = "".join(f"<div>{html.escape(s)}</div>" for s in re.split(r"(?<=\.)\s+", last))
    s8 = f'<div class="card">{card}</div>'

    return [
        {"name": "01-readme-top", "body": s1, "attr": True,
         "cap": f"{rm}, lines 1-{r_end + 1} (unedited)"},
        {"name": "02-terminal", "body": s2, "attr": True,
         "cap": f"{rm}, lines {c0 + 1}-{c1} (Quick start commands; run output not shown: no saved log of a run)"},
        {"name": "03-web-view", "body": s3, "attr": True,
         "cap": "docs/screenshots/05-web-view.png (top), the web view rendered from out/memo-2026-12-10T180634.html"},
        {"name": "04-virtual-pools", "body": s4, "attr": True,
         "cap": f"{rmemo}, lines {p0 + 1} and {v[0] + 1}-{v[-1] + 1} (unedited)"},
        {"name": "05-zerebro", "body": s5, "attr": True,
         "cap": f"{rmemo}, lines {z0 + 1}-{z1} (unedited)"},
        {"name": "06-pnut-fartcoin", "body": s6, "attr": False, "table": True,
         "cap": f"{rmemo}, lines {t0 + 1}-{t0 + 2}, {pn + 1}, {fc + 1}, {note + 1} (table header, PNUT, FARTCOIN, source note; unedited)"},
        {"name": "07-agent-prompt", "body": s7, "attr": True,
         "cap": f"{rprompt}, lines 1-{p_json + 3} of {len(prompt)} (unedited; the Claude API is not called by default)"},
        {"name": "08-attribution", "body": s8, "attr": False,
         "cap": f"{SCRIPT.relative_to(ROOT)}, last row of the table (narration text)"},
    ]


CSS = """
html,body{margin:0;width:%(W)dpx;height:%(H)dpx;overflow:hidden;background:#fff}
body{font-family:-apple-system,'Helvetica Neue',sans-serif;color:#1f2328;position:relative}
#content{position:absolute;left:70px;right:70px;top:44px;height:%(CH)dpx;overflow:hidden}
#inner{font-size:30px;line-height:1.5}
h1{font-size:1.45em;margin:0 0 .4em} h2{font-size:1.2em;border-bottom:1px solid #d0d7de;padding-bottom:4px;margin:.2em 0 .5em}
h3{font-size:1.15em;margin:0 0 .4em}
p{margin:.35em 0}
blockquote{margin:.3em 0;padding:.2em .6em;border-left:6px solid #d0d7de;color:#57606a;background:#f6f8fa}
ul{margin:.3em 0;padding-left:1.1em} li{margin:.15em 0;overflow-wrap:anywhere}
table{border-collapse:collapse;margin:.2em 0}
th,td{border:1px solid #d0d7de;padding:.25em .4em;vertical-align:top} th{background:#f6f8fa}
tr.cand td:first-child{background:#dafbe1;font-weight:600} tr.watch td:first-child{background:#fff8c5}
tr.excl td:first-child{background:#ffebe9}
p.note{font-style:italic;color:#57606a}
code{font-family:Menlo,monospace;font-size:.92em;background:#f6f8fa;padding:0 .15em}
pre{white-space:pre-wrap;font-family:Menlo,monospace;background:#f6f8fa;padding:.6em;border-radius:6px;margin:0;font-size:.85em}
.term{background:#1e1e1e;color:#e6e6e6;font-family:Menlo,monospace;border-radius:10px;padding:0 0 .6em;font-size:.9em}
.term .bar{background:#3a3a3a;border-radius:10px 10px 0 0;padding:.35em .6em;margin-bottom:.5em}
.term .bar i{display:inline-block;width:.6em;height:.6em;border-radius:50%%;background:#ff5f56;margin-right:.35em}
.term .bar i+i{background:#ffbd2e} .term .bar i+i+i{background:#27c93f}
.term div{padding:.05em .8em;white-space:pre} .term .ps{color:#7ee787}
.term .hl{background:#264f78}
.card{display:flex;flex-direction:column;justify-content:center;align-items:center;height:%(CH)dpx;text-align:center;font-size:1.5em;font-weight:600;gap:.6em}
#cap{position:absolute;left:70px;right:70px;top:%(CAPY)dpx;font-size:20px;color:#6e7781}
#attr{position:absolute;left:0;right:0;top:%(ATY)dpx;height:46px;line-height:46px;background:#eef2f6;
 border-top:1px solid #d0d7de;text-align:center;font-size:22px;color:#24292f}
#sub{position:absolute;left:0;right:0;bottom:0;height:%(SH)dpx;background:#111;color:#fff;display:flex;
 align-items:center;justify-content:center;text-align:center;padding:0 90px;box-sizing:border-box;font-size:36px;line-height:1.3}
"""
SUB_H = 150
ATTR_Y = H - SUB_H - 46
CAP_Y = ATTR_Y - 36
CONTENT_H = CAP_Y - 44 - 10

FIT_JS = """
<script>
(function(){var box=document.getElementById('content'),inn=document.getElementById('inner'),f=40;
 inn.style.fontSize=f+'px';
 while(f>14&&(inn.scrollHeight>box.clientHeight||inn.scrollWidth>box.clientWidth)){f-=1;inn.style.fontSize=f+'px';}
 var s=document.getElementById('sub');if(s){var g=36;while(g>24&&s.scrollHeight>s.clientHeight){g-=1;s.style.fontSize=g+'px';}}
})();
</script>"""


def frame_html(sc: dict, subtitle: str | None) -> str:
    css = CSS % {"W": W, "H": H, "CH": CONTENT_H, "CAPY": CAP_Y, "ATY": ATTR_Y, "SH": SUB_H}
    if sc.get("table"):
        css += "th,td{font-size:.62em}"
    parts = [f'<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head><body>',
             f'<div id="content"><div id="inner">{sc["body"]}</div></div>',
             f'<div id="cap">Source: {html.escape(sc["cap"])}</div>']
    if sc["attr"]:
        parts.append(f'<div id="attr">{ATTR_BAR}</div>')
    if subtitle is not None:
        parts.append(f'<div id="sub">{html.escape(subtitle)}</div>')
    parts.append(FIT_JS + "</body></html>")
    return "".join(parts)


def shoot(doc: str, png: Path, tmp: Path) -> None:
    hp = tmp / (png.stem + ".html")
    hp.write_text(doc, encoding="utf-8")
    render.chrome([f"--window-size={W},{H}", f"--screenshot={png}", hp.as_uri()])
    if not png.exists():
        raise SystemExit(f"Chrome did not write {png}")


# ---------- audio / video ----------

def run(cmd: list[str]) -> str:
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"failed: {' '.join(cmd)}\n{r.stderr[-2000:]}")
    return r.stdout


def duration(p: Path) -> float:
    return float(run([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]).strip())


def srt_time(t: float) -> str:
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def main() -> int:
    for exe in (FFMPEG, FFPROBE, render.CHROME, "/usr/bin/say"):
        if not Path(exe).exists():
            print("missing:", exe, file=sys.stderr)
            return 1
    rows = script_rows()
    scs = scenes()
    FRAMES.mkdir(exist_ok=True)
    for old in FRAMES.glob("*.png"):
        old.unlink()

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        segs = []  # (png, wav, seconds, text)
        for i, (row, sc) in enumerate(zip(rows, scs), 1):
            shoot(frame_html(sc, None), FRAMES / f"{sc['name']}.png", tmp)
            cs = chunks(row["text"])
            for j, text in enumerate(cs, 1):
                tag = f"{i:02d}-{j:02d}"
                aiff = tmp / f"{tag}.aiff"
                run(["/usr/bin/say", "-v", VOICE, "-r", str(RATE), "-o", str(aiff), text])
                d = duration(aiff)
                if j == len(cs):
                    d += PAD
                # round to whole video frames (30 fps) so audio and pictures stay aligned
                d = round(d * 30) / 30
                wav = tmp / f"{tag}.wav"
                run([FFMPEG, "-y", "-v", "error", "-i", str(aiff), "-af", "apad", "-t", f"{d:.6f}",
                     "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(wav)])
                png = tmp / f"{tag}.png"
                shoot(frame_html(sc, text), png, tmp)
                segs.append((png, wav, d, text))
            print(f"row {i} ({row['time']}): {len(cs)} chunks, {sum(s[2] for s in segs if s[0].name.startswith(f'{i:02d}-')):.2f}s")

        total = sum(s[2] for s in segs)
        print(f"planned total {total:.2f}s")
        if total > MAX_TOTAL:
            raise SystemExit(f"too long: {total:.2f}s > {MAX_TOTAL}s; raise RATE")

        alist = tmp / "audio.txt"
        alist.write_text("".join(f"file '{s[1]}'\n" for s in segs))
        audio = tmp / "audio.wav"
        run([FFMPEG, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(alist), "-c", "copy", str(audio)])

        vlist = tmp / "video.txt"
        body = "".join(f"file '{s[0]}'\nduration {s[2]:.6f}\n" for s in segs)
        vlist.write_text(body + f"file '{segs[-1][0]}'\n")
        mp4 = HERE / "demo-draft.mp4"
        run([FFMPEG, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(vlist), "-i", str(audio),
             "-vf", f"fps=30,scale={W}:{H},format=yuv420p", "-c:v", "libx264", "-preset", "medium",
             "-crf", "20", "-tune", "stillimage", "-c:a", "aac", "-b:a", "160k", "-shortest",
             "-movflags", "+faststart", str(mp4)])

        t = 0.0
        srt = []
        for n, (_, _, d, text) in enumerate(segs, 1):
            srt.append(f"{n}\n{srt_time(t)} --> {srt_time(t + d)}\n{text}\n")
            t += d
        (HERE / "demo-draft.srt").write_text("\n".join(srt), encoding="utf-8")

    print(f"wrote {mp4.relative_to(ROOT)}: {duration(mp4):.3f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
