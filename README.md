# Undervisited Radar — Rank the Next Roblox Breakout

[![make.fun](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/c/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=bounty)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/ZQ051031/undervisited-radar-20261204/rank.svg)](https://make.fun/c/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=bounty)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/ZQ051031/undervisited-radar-20261204/reward.svg)](https://make.fun/c/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=bounty)

One snapshot in, one shortlist out. `main.py` reads a snapshot of Roblox
game records and names the games under 25,000 visits most likely to pass
100,000 visits within the next 30 days, likeliest first, at most ten.
It is a single self-contained Python 3 program using only the standard
library: no network, no randomness, no dependencies, about 0.05 seconds
per snapshot, and two runs over the same snapshot write byte-identical
output.

## What the practice snapshots taught

The twelve public practice snapshots (three quiet weeks, three normal,
three viral, three with no breakouts at all) reward a forecaster that
knows which signals to trust and which to throw away:

- **The week sets the scale.** In a viral week the whole platform
  drifts up and even middling growers clear 100,000 visits; in a dead
  week nothing does. The share of established games (25,000 visits or
  more) whose daily visits are rising separates the four kinds cleanly
  — about 0.9 in viral weeks, 0.5 in normal ones, 0.3 in quiet ones,
  0.15 when nothing breaks out — so the program measures the week from
  the snapshot itself instead of guessing.
- **Level must be spike-proof.** Ranking by recent daily visits fails:
  the top games by that measure are usually one-day spikes that fade
  within days. The program uses the median of the nonzero days in the
  last week as its level, and a median-filtered growth slope, so a
  single huge day cannot inflate either.
- **Launches and growers are different animals.** A game with a few
  days of history can explode or fizzle, and almost all of its
  breakouts happen in viral weeks; a steady grower breaks out when its
  slope, level, and staying power (favorites share, session length)
  imply enough growth to cover the gap to 100,000. One model cannot
  serve both, so there are two: an established-game model and a launch
  model, each fitted on the practice snapshots.
- **Some games are traps.** A launch already fading from its first day
  almost never breaks out (one out of about fifty in the practice set),
  and neither does a game whose last day collapses after a spike. Both
  are excluded outright. A game with one or two days of history gets
  no trend score at all — a slope over that little data saturates at
  its cap for breakouts and duds alike.
- **Short lists win quiet weeks.** With only two or three breakouts,
  listing ten names dilutes the score badly, so only games clearing a
  fixed score bar are listed. A week where nothing clears the bar gets
  an empty list, which is exactly the right answer when nothing breaks
  out.

## The program

`main.py` takes the input directory from `MAKEFUN_INPUT_DIR`
(default `/input`) and the output directory from
`MAKEFUN_OUTPUT_DIR` (default `/output`). For each `*.in` file it
parses the snapshot, scores every eligible game with the model for
its archetype, applies the week gate and the trap exclusions, and
writes `{"ranked": [...]}` to the matching `.out` file. If a snapshot
cannot be read, it writes an empty list rather than crashing, so one
bad case can never take down the run.

Run it locally with:

```sh
mkdir -p out
MAKEFUN_INPUT_DIR=input MAKEFUN_OUTPUT_DIR=out python3 main.py
```

## Measured results

Scored with the kit's own checker on all thirteen public examples
(the twelve practice snapshots plus the worked example):

| case | score | bar | | case | score | bar | |
| ---- | ----- | --- | --- | ---- | ----- | --- | --- |
| ex1  | 1.000 | 1.0 | pass | p07  | 0.637 | 0.4 | pass |
| p01  | 0.000 | 0.4 | fail | p08  | 0.864 | 0.4 | pass |
| p02  | 0.469 | 0.4 | pass | p09  | 0.708 | 0.4 | pass |
| p03  | 0.765 | 0.4 | pass | p10  | 1.000 | 0.4 | pass |
| p04  | 0.415 | 0.4 | pass | p11  | 1.000 | 0.4 | pass |
| p05  | 0.586 | 0.4 | pass | p12  | 1.000 | 0.4 | pass |
| p06  | 0.384 | 0.4 | fail | | | | |

Total **8.83 out of 13**, with 11 of 13 cases passing their bar. The
honest out-of-sample estimate is leave-one-snapshot-out validation of
the same approach: **8.35 out of 13, 10 of 13 passing**. The two misses
are both quiet weeks, where the breakouts are near-ties with games
that fall just short — the hardest cases in the set, and the ones with
the least signal to learn from.

## Files

- `main.py` — the whole entry: feature extraction, both fitted models,
  week gating, trap exclusions, ranking.
- `README.md` — this file.
- `LICENSE` — MIT.
