#!/usr/bin/env python3
"""Set every punctuation mark in type, one story per row, one mark picked out in vermilion (or none).

    python3 punctuation/draw.py [out/punctuation/marks.json] [--out out/punctuation/print.png] [--mark colon]
                    [--title "A decade in punctuation"] [--credit "Your Name"]

Writes a 2160x2700 PNG (4:5) through Chrome, plus the HTML page it was made from.
Without Chrome you still get the page.
"""
import argparse, base64, bisect, html, json, os, pathlib, shutil, subprocess, sys, tempfile

GLYPHS = {"comma": ",", "period": ".", "question": "?", "exclamation": "!", "colon": ":", "semicolon": ";", "dash": "—",
          "hyphen": "-", "ellipsis": "…", "quote": "”", "apostrophe": "’", "parenthesis": ")"}
NAMES = {"exclamation": "Exclamation points", "question": "Question marks", "quote": "Quotation marks",
         "dash": "Dashes", "parenthesis": "Parentheses", "ellipsis": "Ellipses"}
W, H, LEFT, X0, X1 = 1080, 1350, 84, 188, 1004  # page, margin, and where rows start and end
TOP, BOTTOM, GAP = 226, 1250, 38                # first row, last row, and the space for silent years
PAPER, INK, SOFT, RED = "#F3EDE2", "#1C1A17", "#7A7064", "#E1381B"
CHROMES = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "msedge",
           "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
           "/Applications/Chromium.app/Contents/MacOS/Chromium",
           "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
           "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
           r"C:\Program Files\Google\Chrome\Application\chrome.exe"]


def page(data, mark, title, credit):
    stories, split = data["stories"], data["split"]
    years = [s["year"] for s in stories]
    n = bisect.bisect_right(years, split)
    silent = years[n] - split > 1
    pitch = min(33, (BOTTOM - TOP - GAP * silent) / (len(stories) - 1))
    k = (pitch / 33) ** 0.6  # type shrinks more slowly than the rows, so it survives a phone
    marks, picked, y = [], [], TOP
    for i, s in enumerate(stories):
        if i == n and silent:
            span = f"{split + 1}–{years[n] - 1}" if years[n] - split > 2 else str(split + 1)
            marks.append(f'<text class="gap" x="{LEFT}" y="{y + 14:.1f}">{span}, no stories</text>')
            y += GAP
        if i == 0 or years[i - 1] != s["year"]:
            marks.append(f'<text class="year" x="{LEFT}" y="{y + 7:.1f}">{s["year"]}</text>')
        for name, places in s["marks"].items():
            for p in places:
                x = X0 + (X1 - X0) * p / s["words"]
                on = name == mark
                (picked if on else marks).append(
                    f'<text x="{x:.1f}" y="{y + (10 if on else 6) * k:.1f}">{html.escape(GLYPHS[name])}</text>')
        y += pitch
    used = [sum(bool(s["marks"].get(mark)) for s in part) for part in (stories[:n], stories[n:])]
    share = lambda u, total: f"all {total}" if u == total else f"{u} of {total}"
    after = f"since {years[n]}" if silent else f"after {split}"
    note = "" if mark == "none" else (
        f'<text class="note" x="{LEFT}" y="176"><tspan fill="{RED}">{NAMES.get(mark, mark.title() + "s")}</tspan> appear in '
        f'{share(used[0], n)} stories through {split}, and in {share(used[1], len(stories) - n)} {after}.</text>')
    faces = "".join(
        f'@font-face{{font-family:"EB Garamond";font-style:{style};font-weight:400 800;src:url(data:font/ttf;base64,'
        f'{base64.b64encode((pathlib.Path(__file__).parents[1] / "fonts" / f).read_bytes()).decode()})}}'
        for style, f in (("normal", "EBGaramond.ttf"), ("italic", "EBGaramond-Italic.ttf")))
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>{html.escape(title)}</title><style>
{faces}
html, body {{ margin: 0; background: {PAPER}; overflow: hidden; }}
svg {{ display: block; font-family: "EB Garamond", serif; font-variant-numeric: oldstyle-nums; }}
.title {{ fill: {INK}; font-size: 34px; font-style: italic; }}
.note {{ fill: {SOFT}; font-size: 19px; }}
.marks {{ fill: {INK}; font-size: {19 * k:.1f}px; text-anchor: middle; }}
.picked {{ fill: {RED}; font-size: {50 * k:.1f}px; font-weight: 800; text-anchor: middle;
  stroke: {PAPER}; stroke-width: {6 * k:.1f}px; paint-order: stroke; stroke-linejoin: round; }}
.year {{ font-size: 21px; text-anchor: start; }}
.gap {{ fill: {SOFT}; font-size: 17px; font-style: italic; text-anchor: start; }}
</style></head><body><svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg">
<rect width="{W}" height="{H}" fill="{PAPER}"/>
<text class="title" x="{LEFT}" y="112">{html.escape(title)}</text>
<text class="note" x="{LEFT}" y="150">Every mark of punctuation, set where it falls. One story per row.</text>
{note}
<g class="marks">{"".join(marks)}</g>
<g class="picked">{"".join(picked)}</g>
<text class="note" x="{LEFT}" y="{H - 48}">{html.escape(credit)}</text>
</svg></body></html>"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("marks", nargs="?", default="out/punctuation/marks.json", type=pathlib.Path)
    ap.add_argument("--out", default="out/punctuation/print.png", type=pathlib.Path)
    ap.add_argument("--mark", default="colon", choices=[*GLYPHS, "none"], help="the mark to pick out in vermilion")
    ap.add_argument("--title", default="A decade in punctuation")
    ap.add_argument("--credit", default="")
    a = ap.parse_args()
    if not a.marks.is_file():
        sys.exit(f"{a.marks} not found. Run analyze.py first.")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    source = a.out.with_suffix(".html")
    source.write_text(page(json.loads(a.marks.read_text(encoding="utf-8")), a.mark, a.title, a.credit), encoding="utf-8")
    chrome = next(filter(None, map(shutil.which, [os.environ.get("CHROME", ""), *CHROMES])), None)
    if not chrome:
        sys.exit(f"Wrote {source}. Chrome was not found, so there is no PNG: set CHROME to its path and rerun.")
    a.out.unlink(missing_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        run = subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={profile}",
                              "--hide-scrollbars", "--force-device-scale-factor=2", f"--window-size={W},{H}",
                              *(["--no-sandbox"] if sys.platform == "linux" else []),
                              f"--screenshot={a.out.resolve()}", source.resolve().as_uri()],
                             capture_output=True, text=True, timeout=120)
    if not a.out.is_file():
        sys.exit(f"Chrome did not write the image:\n{run.stderr[-1500:]}")
    print(f"Wrote {a.out} and {source}")


if __name__ == "__main__":
    main()
