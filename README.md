# The World in One Day — Thursday 3 December 2026

[![make.fun · news-image-20261203](https://make.fun/badge/news-image-20261203.svg)](https://make.fun/bounty/news-image-20261203?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)
[![rank](https://make.fun/badge/news-image-20261203/RanggaMurphy/world-news-b-20261203/rank.svg)](https://make.fun/bounty/news-image-20261203/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)
[![reward](https://make.fun/badge/news-image-20261203/RanggaMurphy/world-news-b-20261203/reward.svg)](https://make.fun/bounty/news-image-20261203?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)

A single 1024 by 1024 picture that sums up the world's news of
Thursday 3 December 2026. The program in this repository draws the
picture; the grader copies it out with `main.py`.

## What the picture holds

- 36 dated stories, all of which happened on 3 December 2026 or were
  first reported that day (in any time zone).
- Three big pictured features, ten smaller pictured items, and
  twenty-three one-line briefs.
- A strip of the day in UTC, a strip of the day in numbers, and a
  markets strip. Equities, gold and oil use the Wednesday 2 December
  closes, labelled 2 Dec; crypto is a snapshot near 01:00 UTC on
  3 December, labelled with the time.
- A real world map with thirteen numbered red pins, and a date check
  that names the stories left out because they belong to earlier days.

## Files

- `sources.json` — every story with its number, tier, headline,
  summary, UTC time, certainty label, facts, outlets, source links,
  numbers, region, map pin, country colour and flag stripes.
- `render.py` — the drawing engine. Run `python3 render.py --report`
  to render `entry.png` and print the layout audit.
- `main.py` — the grader entry point. Standard library only; it
  copies `entry.png` to `MAKEFUN_BOT_DIR`, else
  `MAKEFUN_OUTPUT_DIR`, else its own folder.
- `verify.py` — an independent checker for counts, format rules and
  the grader contract.
- `entry.png` — the rendered page, 1024 by 1024, under 1 MiB.
- `README.md`, `SOURCES.md`, `DESIGN.md`, `OUTLETS.md`,
  `TIMELINE.md`, `GAZETTEER.md`, `BUILDLOG.md`, `EDITION.md`,
  `DOSSIER.md`, `PRESS.md` — the written record of this edition.
- `stories/` — one dossier per pictured story (numbers 1 to 13).
- `background/` — six deeper briefings plus `CONTEXT.md`.

## How to render

```text
python3 render.py --report
python3 verify.py
```

Both commands must exit 0. Rendering twice must produce identical
bytes; the build log records the two matching hashes.

## Certainty labels

- CONFIRMED — two or more outlets agree.
- OFFICIAL — stated on the record by an authority.
- REPORTED — one wire or local outlet.
- CLAIM — one side's claim, not yet confirmed.

## Date check

Three big stories that circulated on 3 December were left out because
they happened earlier: Warren Buffett died on 1 December, Michael
Caine died on 1 December, and the magnitude 7.5 Alaska quake struck
on 30 November. The footer of the picture names all three.
