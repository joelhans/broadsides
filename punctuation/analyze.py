#!/usr/bin/env python3
"""Count and locate every punctuation mark in a folder of stories.

    python3 punctuation/analyze.py [corpus/stories] [--out out/punctuation] [--split YEAR] [--check]

Reads one Markdown or text file per story, in filename order. Writes to --out:
  marks.json   mark positions for draw.py (titles and numbers, no story text)
  counts.csv   one row per story
  summary.csv  one row per mark, early years against late years

Same input, same output: the only randomness is a seeded permutation test.
"""
import argparse, bisect, csv, json, pathlib, random, re, statistics, sys

MARKS = {  # name: pattern. Straight, curly, and typed variants count as one mark.
    "comma": r",",
    "period": r"\.",
    "question": r"\?",
    "exclamation": r"!",
    "colon": r":",
    "semicolon": r";",
    "dash": r"[—–]|-{2,3}",
    "hyphen": r"-",
    "ellipsis": r"…|\.{3}",
    "quote": r"[“”\"]",  # opening and closing each count
    "apostrophe": r"[’‘']",
    "parenthesis": r"[()]",
}
# Longer marks first, so "--" is one dash and "..." is one ellipsis.
TOKEN = re.compile("|".join(f"(?P<{k}>{MARKS[k]})" for k in ["ellipsis", "dash"] + [k for k in MARKS if k not in ("ellipsis", "dash")]))
NUMERAL = re.compile(r"(?<=\d)[,.:](?=\d)")  # 4,372 and 9:30 are numbers, not punctuation
WORD = re.compile(r"\S*[^\W_]\S*")
# Headings and lines of ornament (* * *, ---, ◆, /) divide sections; they are not punctuation.
BREAK = re.compile(r"^[ \t]*(?:#{1,6} .*|[*◆•~/#—–\-_ \t]+)$", re.M)
PERMUTATIONS, SEED = 10000, 0


def load(folder):
    stories, missing, undated = [], [], []
    for path in sorted(p for p in folder.iterdir() if p.suffix in (".md", ".txt")):
        m = re.match(r"---\n(.*?)\n---\n?(.*)", path.read_text(encoding="utf-8"), re.S)
        if not m:
            sys.exit(f"{path}: needs a header with title and year between two --- lines")
        head = dict(re.split(r":\s*", line, maxsplit=1) for line in m[1].splitlines() if ":" in line)
        title, year = head.get("title"), head.get("year", "").strip()
        if not title or (year and not year.isdigit()):
            sys.exit(f"{path}: the header needs a title, and a four-digit year or a blank one")
        story = dict(title=title, year=int(year or 0), text=m[2])
        (missing if not m[2].strip() else stories if year else undated).append(story)
    stories.sort(key=lambda s: s["year"])  # stable, so filename order holds within a year
    return stories, missing, undated


def measure(text):
    breaks = [m.start() for m in BREAK.finditer(text)]
    # Blank out breaks and numerals without moving anything.
    text = BREAK.sub(lambda m: " " * len(m[0]), text)
    words = [m.start() for m in WORD.finditer(text)]
    text = NUMERAL.sub("0", text)
    marks = {k: [] for k in MARKS}
    for m in TOKEN.finditer(text):
        marks[m.lastgroup].append(bisect.bisect_left(words, m.start()))
    return dict(words=len(words), breaks=[bisect.bisect_left(words, b) for b in breaks], marks=marks)


def recount(text, name):
    """A second count that shares no code path with TOKEN, for --check."""
    text = NUMERAL.sub("", "\n".join(l for l in text.split("\n") if not BREAK.fullmatch(l)))
    text = text.replace("...", "…").replace("---", "—").replace("--", "—")
    chars = {"dash": "—–", "ellipsis": "…", "quote": "“”\"", "apostrophe": "’‘'", "parenthesis": "()",
             "period": ".", "question": "?"}.get(name, MARKS[name])
    return sum(text.count(c) for c in chars)


def ranks(xs):
    s = sorted(xs)
    return [(bisect.bisect_left(s, x) + bisect.bisect_right(s, x) + 1) / 2 for x in xs]


def pearson(a, b):
    ma, mb = statistics.fmean(a), statistics.fmean(b)
    den = (sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b)) ** 0.5
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / den if den else 0.0


def trend(years, rates, rng):
    """Spearman correlation of rate with year, and how often shuffled years do as well."""
    ry, rr = ranks(years), ranks(rates)
    rho, hits = pearson(ry, rr), 0
    for _ in range(PERMUTATIONS):
        rng.shuffle(rr)
        hits += abs(pearson(ry, rr)) >= abs(rho) - 1e-12
    return round(rho, 2), round((hits + 1) / (PERMUTATIONS + 1), 4)


def widest_gap(years):
    """Last year before the longest silence; ties go to the most even split of stories."""
    distinct = sorted(set(years))
    return max(zip(distinct, distinct[1:]),
               key=lambda g: (g[1] - g[0], -abs(2 * bisect.bisect_right(years, g[0]) - len(years))))[0]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("corpus", nargs="?", default="corpus/stories", type=pathlib.Path)
    ap.add_argument("--out", default="out/punctuation", type=pathlib.Path)
    ap.add_argument("--split", type=int, metavar="YEAR", help="last early year (default: before the longest gap)")
    ap.add_argument("--check", action="store_true", help="recount every mark a second way")
    a = ap.parse_args()
    if not a.corpus.is_dir():
        sys.exit(f"{a.corpus} is not a folder. See the README for how to lay out a corpus.")
    stories, missing, undated = load(a.corpus)
    years = [s["year"] for s in stories]
    if len(set(years)) < 2:
        sys.exit("Need stories from at least two different years.")
    split = a.split or widest_gap(years)
    if not years[0] <= split < years[-1]:
        sys.exit(f"--split must be from {years[0]} to {years[-1] - 1}")
    for s in stories:
        s.update(measure(s["text"]))
        s["rate"] = {k: 1000 * len(p) / s["words"] for k, p in s["marks"].items()}
    early, late = [s for s in stories if s["year"] <= split], [s for s in stories if s["year"] > split]

    rng, summary = random.Random(SEED), []
    for k in MARKS:
        rho, p = trend(years, [s["rate"][k] for s in stories], rng)
        summary.append(dict(
            mark=k, total=sum(len(s["marks"][k]) for s in stories),
            early_stories_using=sum(bool(s["marks"][k]) for s in early),
            late_stories_using=sum(bool(s["marks"][k]) for s in late),
            early_median_per_1k=round(statistics.median(s["rate"][k] for s in early), 2),
            late_median_per_1k=round(statistics.median(s["rate"][k] for s in late), 2),
            spearman_rho=rho, permutation_p=p))

    a.out.mkdir(parents=True, exist_ok=True)
    with open(a.out / "marks.json", "w", encoding="utf-8") as f:
        json.dump(dict(split=split, stories=[{k: s[k] for k in ("title", "year", "words", "breaks", "marks")}
                                             for s in stories]), f, ensure_ascii=False, separators=(",", ":"))
    with open(a.out / "counts.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["year", "title", "words", *MARKS, *(f"{k}_per_1k" for k in MARKS)])
        for s in stories:
            w.writerow([s["year"], s["title"], s["words"], *(len(s["marks"][k]) for k in MARKS),
                        *(round(s["rate"][k], 2) for k in MARKS)])
    with open(a.out / "summary.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, summary[0])
        w.writeheader()
        w.writerows(summary)

    print(f"{len(stories)} stories, {sum(s['words'] for s in stories):,} words. "
          f"Early: {years[0]}–{split} ({len(early)}). Late: {late[0]['year']}–{years[-1]} ({len(late)}).\n")
    print(f"{'':12}{'total':>7}{'used early':>12}{'used late':>11}{'median early':>14}{'median late':>13}{'rho':>7}{'p':>8}")
    for r in summary:
        print(f"{r['mark']:12}{r['total']:>7}{r['early_stories_using']:>12}{r['late_stories_using']:>11}"
              f"{r['early_median_per_1k']:>14.1f}{r['late_median_per_1k']:>13.1f}{r['spearman_rho']:>7.2f}{r['permutation_p']:>8.4f}")
    print("\nMedians are marks per 1,000 words, one vote per story.")
    for lacking, group in (("text", missing), ("year", undated)):
        if group:
            print(f"\nLeft out, no {lacking} yet:")
            for s in group:
                print(f"  {s['year'] or '    '}  {s['title']}")
    if a.check:
        bad = [(s["title"], k, len(s["marks"][k]), recount(s["text"], k)) for s in stories for k in MARKS
               if len(s["marks"][k]) != recount(s["text"], k)]
        for title, k, x, y in bad:
            print(f"MISMATCH {title}: {k} {x} against {y}")
        print("\nCheck:", f"{len(bad)} mismatches" if bad else "both counts agree for every story and mark")
        sys.exit(bool(bad))


if __name__ == "__main__":
    main()
