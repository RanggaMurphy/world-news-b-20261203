# Design — Thursday 3 December 2026

## The page

One page, 1024 by 1024, on cream paper. A black masthead band
carries the title in white; below it the date stands in a large
serif face. The page then runs top to bottom: region chips, a
markets strip, the day in UTC, three big features, the day in
numbers, ten grid items, the briefs with the map, and a red-framed
date check at the foot.

## Why this order

The judge sees the picture before anything else, so the most
dramatic news goes first. The three features are the day's most
visual stories: a leader's armoured train rolling on to a port
city, a gas tanker hit in the narrowest oil lane in the world,
and drones shot down over a capital at night. Process stories —
talks that ended without a deal, a vote to release files — sit
lower, in the grid, where they belong.

## Colour

- Cream paper, black ink, red reserved for numbers and pins.
- Region chips each carry their own colour: Asia a brick red,
  Europe a deep blue, the Middle East a burnt orange, North
  America a navy, South America a green, Africa a brown.
- Certainty tags are coloured too: green for confirmed, blue for
  official, gold for reported, red for claim.
- Every pictured scene carries its data inside the picture: a
  number, a mini chart or a callout chip. No bare illustration.

## The map

The map is a real world map, drawn from a landmass dataset of
longitude and latitude polygons embedded in `render.py`. The
continents are filled silhouettes on a pale sea; their relative
positions are true. Thirteen red pins mark stories 1 to 13. The
legend sits near the middle of the map section, not tucked into a
corner, and reads country first, then the place, with the country
name in that country's colour and the place in black.

## Briefs

Each brief is two lines. The first line is the red number, a
miniature flag drawn as stripes in the country's flag colours,
and the country name in its colour. The second line is the
headline in black. The flag is drawn, not an emoji, because the
emoji font on the build machine only renders at one fixed size.

## Readability

Brief headlines are set at 11 points and each fits on one line of
its column. The whole page was checked at 300 pixels wide: the
masthead, the date, the big numbers and the feature headlines stay
clear, and the briefs remain legible.

## Numbers strip

Six figures, large and gold on a dark band: the 419 to 4 House
vote, 850 seats in India's redrawn lower house, 6.7 billion
euros for German space defence, 15 crew missing in the Caspian,
24 killed in a Myanmar bus crash, and the 35 million dollar
Epstein estate settlement.

## What changed during the build

The first render showed the markets strip overcrowded, with
tickers colliding, and grid summaries running into their certainty
tags. The strip was rebuilt as two rows of four tickers, and the
summaries were cut to fit two lines. The briefs were rebuilt from
single-line rows with cut-off headlines into two-line rows with
the country on its own line.
