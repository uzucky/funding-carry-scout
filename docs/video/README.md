# Demo video

`demo-draft.mp4` is the submission video (2:48). The narration is a synthetic macOS voice (`say -v Samantha -r 150`), not a human recording. Subtitles are burned into the picture; the same text is in `demo-draft.srt`.

- Narration and subtitles: the quoted Narration column of `docs/demo-script.md`, unchanged.
- Pictures: line ranges cut from `README.md`, `out/memo-2026-12-10T180634.md` and `out/agent-prompt-2026-12-10T180634.md`, plus the top of the web view (`docs/screenshots/05-web-view.png`, rendered from `out/memo-2026-12-10T180634.html`), all rendered with headless Chrome (same approach as `docs/screenshots/render.py`). No numbers are typed by hand; the caption on each frame names the source file (and lines).
- Every frame with CoinGecko / GeckoTerminal data shows the attribution (in the excerpt itself, or in a bar above the subtitles).
- The terminal frame shows the Quick start commands only. No saved log of a run was available, so no run output is shown.
- `frames/` holds one picture per script row, without subtitles.

Research only, not financial advice.

## Rebuild

```
python3 docs/video/build.py
```

Needs macOS `say`, `ffmpeg` / `ffprobe` (`/opt/homebrew/bin`) and Google Chrome. No network access and no API key. The script stops if the total runs over 2:58.
