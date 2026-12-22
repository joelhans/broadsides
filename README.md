# Broadsides

A broadside is a single sheet printed on one side, the kind small presses still make for a poem. These are made by script from a writer's whole body of work.

Each broadside has its own folder, and all of them read the same `corpus/`. The first one is [punctuation](#punctuation).

The scripts are plain Python 3.10 or later with nothing to install. Drawing a PNG needs Chrome, Chromium, Edge, or Brave. No language model is involved, and the same stories always give the same numbers.

## Punctuation

Strip the stories down to their punctuation, line them up by year, and see what changes.

![Sixty-nine stories by Joel Hans, one per row, with colons in vermilion](punctuation/example/print.png)

`analyze.py` counts and locates every mark. `draw.py` sets those marks in type. The example holds mark positions, not stories, so anyone can redraw it:

```bash
python3 punctuation/draw.py punctuation/example/marks.json \
  --title "16 years and 69 short stories in punctuation" --credit "joelhans.com/stories"
```

Try `--mark hyphen`, or any other mark, or `--mark none` to leave them all black. Rows are all one width; `--to-scale` makes each as long as its story, so the longest story spans the page. The image lands in `out/punctuation/print.png`.

What counts:

- Straight and curly quotes count as the same mark, and so do en dashes, em dashes, and `--`.
- An opening quote and a closing quote count as two marks.
- Commas, periods, and colons inside numbers, such as 4,372 or 9:30, don't count.
- Headings (`## 2`) and lines of ornament (`* * *`, `◆`, `/`) are section breaks. They don't count.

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

The year sets the order, and the filename breaks ties within a year. A file with no story, or with a blank `year:`, is listed and left out, so you can keep a full bibliography and fill it in over time.

```bash
python3 punctuation/analyze.py --check
python3 punctuation/draw.py --title "A decade in punctuation" --credit "Your Name"
```

`--check` counts every mark a second way and fails if the two disagree. `out/punctuation/counts.csv` has one row per story, and `summary.csv` compares early years with late ones. The split falls before the longest gap in publication; choose your own with `--split 2018`.

## Keep the stories private

Git ignores `corpus/` and `out/`, so the stories stay on your computer. `marks.json` contains titles, years, word counts, and mark positions, but no sentences from the stories.

The type is [EB Garamond](https://github.com/octaviopardo/EBGaramond12), under the [SIL Open Font License](fonts/OFL.txt).
