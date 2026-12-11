"""Screenshot the HTML view (out/memo-<stamp>.html, made by scout/html_view.py) with headless Chrome.

Usage:
    python3 scout/html_view.py data/step2-2026-12-10T180634.json
    python3 docs/screenshots/render_web.py      # writes docs/screenshots/05-web-view.png

Only the Python standard library and a local Chrome are needed. The page is shown as generated (no edits).
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
STAMP = "2026-12-10T180634"
PAGE = ROOT / "out" / f"memo-{STAMP}.html"
PNG = Path(__file__).resolve().parent / "05-web-view.png"
WIDTH, HEIGHT = 1400, 1360


def main() -> int:
    if not Path(CHROME).exists():
        print("Google Chrome not found:", CHROME, file=sys.stderr)
        return 1
    if not PAGE.exists():
        print("Run scout/html_view.py first:", PAGE, file=sys.stderr)
        return 1
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                    f"--window-size={WIDTH},{HEIGHT}", f"--screenshot={PNG}", PAGE.as_uri()],
                   capture_output=True, text=True, timeout=120)
    print(PNG.relative_to(ROOT), f"{WIDTH}x{HEIGHT}", "ok" if PNG.exists() else "MISSING")
    return 0


if __name__ == "__main__":
    sys.exit(main())
