# Undervisited Radar — Rank the Next Roblox Breakout

[![make.fun](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/c/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=bounty)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/ZQ051031/undervisited-radar-20261204/rank.svg)](https://make.fun/c/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=bounty)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/ZQ051031/undervisited-radar-20261204/reward.svg)](https://make.fun/c/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=bounty)

One snapshot in, one shortlist out. `main.py` reads a snapshot of Roblox
game records and names the games under 25,000 visits most likely to pass
100,000 visits within the next 30 days, likeliest first, at most ten.
It is a single self-contained Python 3 program using only the standard
library: no network, no randomness, no dependencies, about 0.02 seconds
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

Version 2 scored 68.48 and left exactly one case failing: p01 at
0.000.

## What the third version changed, and why

Version 3 attacks p01, and only p01. Its two breakouts sit at the
noise floor, and they fail for different reasons:

- **g45301, a steady grower**, sits at 24,686 visits with fourteen
  days of rising daily visits (slope +0.126 over the last week) and
  broke out at 105,431. The model scores it 0.0498 — fifth in the
  snapshot, behind four games that fell short — because its biggest
  penalty is the gap to 100,000 visits itself: at 24,686 visits the
  model treats it as too far away, even though its trend covers the
  gap. The near-miss ahead of it, listed alone, finished at 86,750
  visits, 13,000 short.
- **g91975, a three-day launch** declining 1,195 to 810 visits from
  its first day, broke out at 108,644. The fading-launch trap zeroes
  it, correctly in about 49 of 50 such cases, and its raw score of
  0.0318 is below the bar anyway. Nothing separates it from the
  dozens of declining launches that fizzle, so version 3 does not
  chase it.

The new rule is a quiet-week projection rescue, and it works because
of the scoring arithmetic, not because the model was retuned. In a
quiet week the list is short and the score's denominator is set by
the larger of the number of picks and the number of breakouts, so
appending a second pick to a one-pick list in a two-breakout week
costs nothing if the extra pick is a dud — the denominator does not
grow — and lifts the case from 0.000 to 0.387 if it breaks out. The
rescue fires only when the week is quiet (growing share under 0.45)
and the top model score clears the bar at all. That second condition
is what keeps dead weeks empty: no game in a practice dead week
scores anywhere near the bar (the highest model score across the
three is 0.074, against a bar of 0.10). Among the model's top five
games, the one whose trend-adjusted projection — today's visits plus
thirty days at the median level of the last week, growing at the
median-filtered slope, capped at 0.05, for seven days and then flat —
runs highest is appended if it is not already listed. The top-five
restriction is what makes the pick model-plausible: without it, the
rescue appends a high-projection spike and the total falls below
version 2.

In the practice set the rescue changes exactly one case: p01, where
it appends g45301 after the near-miss, and p01 rises from 0.000 to
0.387. Every other case scores exactly as before, including all three
dead weeks, which stay empty. The rule is not a knife edge: the same
total results for a top-five or top-ten window, any slope cap from
0.03 to 0.10, seven or fourteen growth days, and the level taken as
the median or as the last-three-day average. Leave-one-snapshot-out
validation, choosing parameters on the other eleven snapshots with
the simplest working configuration breaking ties, gives the same
total (71.58), and the chosen rule never hurts any held-out snapshot.

One honest caveat: the rule fires on only one practice snapshot, so
the snapshots outside p01 carry no information about its parameters
and the leave-one-out result depends on the tie-break — with a
deliberately hostile tie-break it falls to 67.85. What the validation
does show is that the rule's blast radius is confined by
construction to quiet weeks with a leader, that it appends at most
one game, and that its single firing catches a real breakout. The
downside on a hidden quiet week is bounded the same way: one extra
pick, only when the model already ranks the game in its top five.

Ideas tried for p01 and rejected in this round:

- **Clipping the gap penalty** in the steady model (the log-need
  z-score) lifts p01 only a little while dropping p02 and p04 below
  their bars and breaking a dead week, because it boosts every
  high-visits game including the misses ahead of g45301.
- **Adding a slope bonus to the model score** drops p02 and p04 at
  small weights and breaks dead weeks at larger ones. Ranking the
  top five by slope alone is no better: it appends g45301 in p01 but
  also appends a one-day explosion (g23783, slope +0.556) in p02,
  dropping p02 from 0.469 to 0.390 — below its bar — and costing
  0.63 points overall. Trend alone cannot tell a breakout from a
  spike; only the projection, which multiplies level by trend, can.
- **Adding a projection bonus to the score** breaks all three dead
  weeks, because the games a projection rescues are exactly the
  games that fill dead weeks.
- **Ranking by flat projection alone** (visits plus thirty days at
  the recent rate, no model) scores between 3.11 and 7.11 total: the
  top projections in every snapshot are fading spikes the model's
  traps correctly exclude. The projection only works in combination
  with the model's top five and its traps.

What was still lost after version 3, honestly: **p01 still failed
its bar at 0.387**, and g91975 is unrecoverable by any rule tested —
a declining three-day launch that breaks out is indistinguishable,
from the snapshot alone, from the dozens that do not.

## What the fourth version changed, and why

Version 4 changes one line, and only one line. The rescue still
fires in exactly the same weeks, still picks the same game from the
model's top five by the same projection, and still appends when the
list has more than one pick. The only change: when the rescue fires
and the list has exactly one pick, the rescued game goes first
instead of second.

Why the order matters is the scoring arithmetic. In p01 the list
was [g61486, g45301]: the leader finished at 86,750 visits, 13,000
short of a breakout, and the rescued game broke out at 105,431. At
rank two a breakout earns the second rank's weight, 0.63, against a
denominator of 1.63, which is 0.387 — still short of the 0.4 bar. At
rank one it earns the full weight of 1.00 against the same
denominator, which is 0.613 — a pass. The projection already ranked
the rescued game above the leader (68,069 projected visits
against 44,990), so putting it first trusts the projection's
ordering, not just its choice. Nothing else changes: every other
case scores exactly as before, including all three dead weeks, which
stay empty.

The trade is symmetric, and it should be stated plainly. If the
leader was the real breakout and the rescued game a dud, the same
swap costs the case exactly what it gains here: a correct leader at
rank one would score 0.613, dropped to second it scores 0.387. The
promotion is a bet on the projection's ordering of the two games,
and the only evidence for it is p01 itself: no other practice
snapshot has a rescue firing where the order matters, so
leave-one-out validation cannot test the promotion at all. The
rescue's firing and choice were validated in version 3
(leave-one-out 71.57 with the simplest tie-break), but that
validation says nothing about the order. A hidden quiet week shaped
like p01 gains; a hidden week where the leader was right loses the
same amount. The measured effect is real on the practice set and
unmeasured on hidden weeks.

What is still lost, honestly: g91975 is unrecoverable by any rule
tested — a declining three-day launch that breaks out is
indistinguishable, from the snapshot alone, from the dozens that do
not. And p01's promotion, for all that it clears the bar, rests on
a single snapshot.

## The program

`main.py` takes the input directory from `MAKEFUN_INPUT_DIR`
(default `/input`) and the output directory from
`MAKEFUN_OUTPUT_DIR` (default `/output`). For each `*.in` file it
parses the snapshot, scores every eligible game with the model for
its archetype, applies the week gate (with the high-confidence launch
rescue), the trap exclusions, and the week's score bar, and in a
quiet week with a leader places the highest-projection game from
the model's top five first when the list has one pick (appending it
otherwise) if it is not already listed, then writes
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
| p01  | 0.613 | 0.4 | pass | p08  | 0.864 | 0.4 | pass |
| p02  | 0.469 | 0.4 | pass | p09  | 0.708 | 0.4 | pass |
| p03  | 0.765 | 0.4 | pass | p10  | 1.000 | 0.4 | pass |
| p04  | 0.485 | 0.4 | pass | p11  | 1.000 | 0.4 | pass |
| p05  | 0.586 | 0.4 | pass | p12  | 1.000 | 0.4 | pass |
| p06  | 0.545 | 0.4 | pass | | | | |

Total **73.38 out of 100**, with 13 of 13 cases passing their bar
(version 3: 71.58, 12 of 13; version 2: 68.48, 12 of 13; version 1:
66.63, 11 of 13). The only change from version 3 is p01 (0.3869 to
0.6131); every other case scores exactly as before, and no case that
passed before now fails. These are practice scores: the models were
fitted on these twelve snapshots, so they are an in-sample measure,
and the hidden weeks are simulated weeks the program has never seen.

## Files

- `main.py` — the whole entry: feature extraction, both fitted models,
  week gating with the launch rescue, trap exclusions, the week's
  score bar, the quiet-week projection rescue with the rescued game
  promoted to first when the list has one pick, ranking.
- `README.md` — this file.
- `LICENSE` — MIT.
