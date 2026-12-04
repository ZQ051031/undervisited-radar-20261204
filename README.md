# Undervisited Radar — Rank the Next Roblox Breakout

[![make.fun](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/c/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=bounty)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/ZQ051031/undervisited-radar-20261204/rank.svg)](https://make.fun/c/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=bounty)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/ZQ051031/undervisited-radar-20261204/reward.svg)](https://make.fun/c/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=bounty)

One snapshot in, one shortlist out. `main.py` reads a snapshot of Roblox
game records and names the games under 25,000 visits most likely to pass
100,000 visits within the next 30 days, likeliest first, at most ten.
It is a single self-contained Python 3 program using only the standard
library: no network, no randomness, no dependencies, about 0.01 seconds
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

## What the second version changed, and why

Version 1 scored 66.63 out of 100 on the practice set and failed two
cases: p01 (0.000) and p06 (0.384, just under the 0.4 bar). Diagnosing
those two before changing anything showed two different problems, and
two changes that each fix one of them without touching the fitted
models:

- **p06: the week gate buried three real launches.** The launch gate
  shrinks every launch score to a twentieth when the week's growing
  share is under 0.6. In p06 (a normal week, growing share 0.567) it
  buried three breakouts the launch model had scored 0.44, 0.18 and
  0.15 — all three would have cleared the bar. Simply softening the
  gate does not work: a graded gate lets just as many dud launches
  through in the quiet weeks, and dropping it entirely breaks a dead
  week. What the data actually supports is narrower: a launch the model
  scores at 0.40 or above is real even outside a viral week. Across
  the practice set, no launch scored that high outside a viral week
  except one — the p06 breakout at 0.44 — while launch scores in dead
  weeks never come near 0.40. So version 2 rescues a launch scored at
  0.40 or above from the gate and leaves the gate itself alone. The
  traps still apply after the rescue.
- **p04 and p06: the tail of the list is mostly noise in a normal
  week.** In normal weeks the model's scores run high enough that the
  9th and 10th picks, just above the 0.10 bar, are almost all games
  that fall short, and each one dilutes the score. Raising the bar to
  0.12 in normal weeks only — the growing share between 0.45 and
  0.65 — trims them and lifts p04 from 0.415 to 0.485 and p06 from
  0.384 to 0.442 before the rescue is even counted. The bar stays at
  0.10 in quiet weeks, where scores run compressed and a 0.05 can be a
  real breakout, and in viral weeks, where the ten-pick cap binds
  first. The choice is not a knife edge: the global bar anywhere
  from 0.105 to 0.12, and the normal-week bar anywhere from 0.12 to
  0.15, all beat version 1, with totals between 67.09 and 67.66 and
  no case that passed before dropping below its bar.

Two ideas were tried and rejected, because a fix that only memorizes
the practice set is worthless against hidden weeks:

- **Refitting with a projected-growth feature** (30-day gain from
  level and slope, divided by the gap to 100,000) looked good on a
  full fit but failed leave-one-snapshot-out validation: it dropped
  the held-out total from 59.01 to 50.26 and even listed a game in a
  held-out dead week. It was not kept.
- **Softening the launch gate across the board** (a graded gate, or
  no gate) gained p06 but lost p02 and p04 to dud launches and, with
  no gate at all, broke a dead week. It was not kept.

What is still lost, honestly: **p01 stays at 0.000.** Its two
breakouts sit at the noise floor — a three-day launch declining from
its first day (which the fading trap excludes, correctly in 49 of 50
such cases) and a steady grower the model ranks behind a near-miss
that fell 13,000 visits short. No rule tested separates them without
breaking another case, so version 2 does not chase p01.

## The program

`main.py` takes the input directory from `MAKEFUN_INPUT_DIR`
(default `/input`) and the output directory from
`MAKEFUN_OUTPUT_DIR` (default `/output`). For each `*.in` file it
parses the snapshot, scores every eligible game with the model for
its archetype, applies the week gate (with the high-confidence launch
rescue), the trap exclusions, and the week's score bar, and writes
`{"ranked": [...]}` to the matching `.out` file. If a snapshot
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
| p04  | 0.485 | 0.4 | pass | p11  | 1.000 | 0.4 | pass |
| p05  | 0.586 | 0.4 | pass | p12  | 1.000 | 0.4 | pass |
| p06  | 0.545 | 0.4 | pass | | | | |

Total **68.48 out of 100**, with 12 of 13 cases passing their bar
(version 1: 66.63, 11 of 13). The two rules changed p04 (0.415 to
0.485) and p06 (0.384 to 0.545); every other case scores exactly as
before, and no case that passed before now fails. These are
practice scores: the models were fitted on these twelve snapshots,
so they are an in-sample measure, and the hidden weeks are simulated
weeks the program has never seen.

## Files

- `main.py` — the whole entry: feature extraction, both fitted models,
  week gating with the launch rescue, trap exclusions, the week's
  score bar, ranking.
- `README.md` — this file.
- `LICENSE` — MIT.
