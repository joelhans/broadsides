# Punctuation portrait

Strip a writer's stories down to their punctuation, line them up by year, and see what changes.

![Forty-five stories by Joel Hans, one per row, with colons in vermilion](examples/joel-hans/print.png)

`analyze.py` counts and locates every mark. `draw.py` sets those marks in type. Both are plain Python 3.10 or later with nothing to install. `draw.py` uses Chrome, Chromium, Edge, or Brave to save the PNG. No language model is involved, and the same stories always give the same numbers.

## Draw the picture above

The example holds mark positions, not stories, so anyone can redraw it:

```bash
python3 draw.py examples/joel-hans/marks.json --credit "Joel Hans · joelhans.com"
```

Try `--mark dash`, or any other mark. The image lands in `out/print.png`.

## Use your own stories

Put one file per story in `corpus/stories/`, as `.md` or `.txt`:

```text
corpus/stories/
  2014-01-first-story.md
  2014-02-second-story.md
  2022-01-later-story.md
```

Each file starts with a title and a year. Add any other lines you like; the scripts ignore them.

```text
---
title: First Story
year: 2014
venue: Some Journal
---

The story starts here.
```

The year sets the order, and the filename breaks ties within a year. A file with a header and no story is reported as missing and left out, so you can keep a full bibliography and fill it in over time.

```bash
python3 analyze.py --check
python3 draw.py --title "A decade in punctuation" --credit "Your Name"
```

`--check` counts every mark a second way and fails if the two disagree. `out/counts.csv` has one row per story, and `out/summary.csv` compares early years with late ones. The split falls before the longest gap in publication; choose your own with `--split 2018`.

## What counts

- Straight and curly quotes count as the same mark, and so do en dashes, em dashes, and `--`.
- An opening quote and a closing quote count as two marks.
- Commas, periods, and colons inside numbers, such as 4,372 or 9:30, don't count.
- Headings (`## 2`) and lines of ornament (`* * *`, `◆`, `/`) are section breaks. They don't count.

## Keep the stories private

Git ignores `corpus/` and `out/` here, so stories can't slip into this repo by accident. Keep the corpus in its own private repo, cloned into that folder. `marks.json` contains titles, years, word counts, and mark positions, but no words from the stories.

The type is [EB Garamond](https://github.com/octaviopardo/EBGaramond12), under the [SIL Open Font License](fonts/OFL.txt).
