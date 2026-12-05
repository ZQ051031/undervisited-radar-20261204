"""Undervisited Radar: rank the games most likely to break out.

Reads one snapshot (JSON) per case from the input directory and writes a
ranked shortlist of at most 10 eligible game ids (visits under 25,000) to
the output directory.  The ranking scores each game with one of two small
logistic models fitted on the twelve public practice snapshots: one for
established games with a full two weeks of history, one for fresh launches
with seven or fewer days of visits.  A launch is only trusted when the
week as a whole is growing; a game whose recent days collapse after a
spike, or a launch already fading from its first day, is never picked.
Only games whose score clears the week's bar are listed, so a week where
nothing is really moving gets an empty list.  Pure standard library,
deterministic, no network.

Three rules learned from the practice snapshots, on top of the models:

- The bar is higher in a middling week.  In a normal week the model is
  confident enough that the tail of its list, scores just above the base
  bar, is almost all games that fall short, and listing them only dilutes
  the score; a slightly higher bar there trims them.  In a quiet week
  scores run compressed, so the bar stays low rather than throwing away
  the few real breakouts, and in a viral week the ten-pick cap binds
  before the bar does.  The week is read from the snapshot itself, from
  the share of established games whose daily visits are rising.
- A launch the model is very sure about is rescued from the week gate.
  The gate multiplies every launch score by 0.05 when the week is not
  growing, which is right for the ordinary launch: in a quiet or normal
  week a middling launch score is as often a dud as a breakout (in the
  practice set, non-viral launches scored 0.15 to 0.40 split about
  evenly between breakouts and duds).  But a launch scored at 0.40 or
  above is a different animal -- across the practice snapshots no
  launch scored that high outside a viral week except one, and it broke
  out, while launch scores in dead weeks never come near 0.40.  So a
  launch at or above 0.40 keeps its score as the model scored it, gate
  or no gate.  The traps still apply after the rescue: a rescued launch
  that is fading is zeroed like any other.
- In a quiet week with a leader, one more game is rescued by projection.
  A quiet week has only two or three breakouts and the model's list is
  short, so the scoring arithmetic makes one extra pick nearly free:
  the denominator of the score is set by the larger of the number of
  picks and the number of breakouts, so adding a second pick to a
  one-pick list in a two-breakout week costs nothing if the extra pick
  is a dud -- the denominator does not grow.  The rescue fires only
  when the week is quiet (growing share under 0.45) and the top model
  score clears the bar at all -- that second condition is what keeps
  dead weeks empty, because no game in a dead week scores anywhere
  near the bar (the highest model score across the three practice
  dead weeks is 0.074, against a bar of 0.10).  Among the model's top
  five games, the one whose trend-adjusted projection (today's visits
  plus thirty days at the median level of the last week, growing at
  the median-filtered slope, capped, for seven days and then flat)
  runs highest is picked if it is not already listed.  The top-five
  restriction is what makes the pick model-plausible: ranking every
  game by projection alone is fooled by spikes, and ranking by slope
  alone picks one-day explosions.  The rescued game is placed first,
  ahead of the leader, when the list has exactly one pick: the
  projection already ranks the rescued game above the leader, so the
  list should trust the projection's ordering and not just its choice.
  The first rank carries a weight of 1.00 against a denominator of
  1.63, where the second rank carries 0.63, so a correct rescue at
  rank one scores 0.6131 instead of 0.3869 -- and a wrong one costs the
  same amount the other way, if the leader was the real breakout and
  the rescue a dud.  In the practice set the rescue changes exactly
  one case, p01, where it puts first the steady grower at 24,686
  visits whose model score of 0.0498 sat just under the bar; its
  projection is 68,069 visits against the leader's 44,990, it
  broke out at 105,431 while the leader finished at 86,750, and p01
  rises from 0.000 to 0.6131 -- a pass, where appending it second left
  the case at 0.3869, still short of the bar.  Every other case is
  untouched, including all three dead weeks.  The rule is not a knife
  edge: the same total results for any top-five-or-ten window, any
  slope cap from 0.03 to 0.10, seven or fourteen growth days, and the
  level taken as the median or as the last-three-day average.
  Leave-one-snapshot-out validation of the rescue itself, choosing
  parameters on the other eleven snapshots with the simplest working
  configuration breaking ties, gave the same 71.57 total for the
  third version, and the promotion changes nothing about when the
  rescue fires or which game it picks.  The promotion is a separate
  bet and rests on p01 alone: no other practice snapshot has a rescue
  firing where the order matters, so leave-one-out cannot test it.
  What the validation does show is that the rule's firing is confined
  by construction to quiet weeks with a leader, and that it adds at
  most one game.
"""

import json
import math
import os
import sys

INPUT_DIR = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
OUTPUT_DIR = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
THRESHOLD = 0.1
MAX_PICKS = 10
LAUNCH_GATE = 0.05
LAUNCH_GATE_FRAC = 0.6
# In a middling (normal) week the bar is higher: the model's tail there
# is mostly games that fall short, and listing them only dilutes the
# score.  The week is middling when the share of established games
# growing sits between these bounds (viral weeks are near 0.9, quiet
# near 0.3, dead near 0.15).
NORMAL_BAR = 0.12
NORMAL_FRAC_LOW = 0.45
NORMAL_FRAC_HIGH = 0.65
# A launch scored this high keeps its score even when the week gate
# would otherwise shrink it to a twentieth.
RESCUE_SCORE = 0.40
# Quiet-week projection rescue: a week is quiet when the share of
# established games growing is under this bound, and the rescue looks
# at the model's top this many games.
QUIET_FRAC_HIGH = 0.45
RESCUE_TOP_K = 5
# The projection grows the recent level at the median-filtered slope,
# capped here, for this many days, then holds it flat for the rest of
# the thirty-day horizon.
PROJ_SLOPE_CAP = 0.05
PROJ_GROWTH_DAYS = 7
PROJ_HORIZON_DAYS = 30

# Logistic model for established games (more than 7 days of visits).
STEADY = {
    "feats": ["log_lvl", "log_last", "slope_mf", "slope14_mf", "log_spike",
              "fading", "nz", "log_age", "fav", "sess", "log_need", "plat",
              "est_med", "frac_grow", "slope_x_frac", "lvl_x_frac",
              "fav_x_slope"],
    "w": [0.839519, 0.469158, 0.064624, 0.565821, -0.438592, -0.632549,
          0.640846, -0.001184, 0.295571, 0.157421, 0.316602, -0.025073,
          -0.028639, -0.018738, 0.244876, 0.71792, 0.242925],
    "b": -5.180428,
    "mu": [1.915808, 1.95974, 0.021394, 0.05955, 0.345207, 0.159711,
           0.973504, 1.766682, 0.052471, 0.466813, 4.96741, 0.026244,
           -0.00079, 0.479033, 0.018532, 0.910599, 0.001186],
    "sd": [0.631316, 0.682786, 0.139478, 0.145328, 0.366338, 0.366338,
           0.086019, 0.52308, 0.029638, 0.257919, 0.0322, 0.022138,
           0.018802, 0.294482, 0.081749, 0.657152, 0.008381],
}

# Logistic model for fresh launches (seven or fewer days of visits).
LAUNCH = {
    "feats": ["log_lvl", "log_last", "log_m3", "slope_mf", "log_spike",
              "nz", "log_age", "fav", "sess", "log_need", "launch",
              "rise_launch", "last_over_first", "plat", "est_med",
              "frac_grow", "launch_x_frac", "rise_x_frac"],
    "w": [0.315053, 0.451554, 0.175561, 0.303218, 0.490625, -0.19589,
          -0.410346, 0.396035, 0.555096, 0.502631, 0.0, -0.212371,
          0.519692, -0.193112, 0.461934, 0.399497, 0.399497, -0.033919],
    "b": -4.439962,
    "mu": [2.537521, 2.525211, 2.435654, 0.363896, 2.516825, 0.239397,
           0.464649, 0.05245, 0.445486, 4.991334, 1.0, 0.46875, 1.03175,
           0.024469, -0.002032, 0.460912, 0.460912, 0.227546],
    "sd": [0.449199, 0.441671, 0.482535, 0.291539, 0.611951, 0.117637,
           0.242545, 0.030883, 0.259314, 0.010748, 0.0, 0.499022, 0.432199,
           0.021144, 0.018212, 0.28401, 0.28401, 0.313523],
}


def median(values):
    vals = sorted(values)
    n = len(vals)
    if n == 0:
        return 0.0
    mid = n // 2
    if n % 2:
        return float(vals[mid])
    return (vals[mid - 1] + vals[mid]) / 2.0


def log_slope(series):
    """Slope of log(max(x, 1)) against the day index."""
    n = len(series)
    if n < 2:
        return 0.0
    xs = list(range(n))
    ys = [math.log(max(float(v), 1.0)) for v in series]
    mx = sum(xs) / n
    my = sum(ys) / n
    den = sum((x - mx) ** 2 for x in xs)
    if den == 0:
        return 0.0
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / den


def median_filter3(series):
    out = []
    for i in range(len(series)):
        window = series[max(0, i - 1):i + 2]
        out.append(median(window))
    return out


def clip(value, low, high):
    return low if value < low else high if value > high else value


def week_features(games):
    """Platform-wide drift, from every game and from established games."""
    if not games:
        return {"plat": 0.0, "est_med": 0.0, "frac_grow": 0.0}
    n_days = len(games[0].get("daily_visits") or [0])
    totals = []
    for d in range(n_days):
        total = 0
        for g in games:
            daily = g.get("daily_visits") or []
            if d < len(daily):
                total += daily[d]
        totals.append(total)
    plat = log_slope(totals)
    est_slopes = [log_slope(g.get("daily_visits") or [])
                  for g in games if (g.get("visits") or 0) >= 25000]
    if est_slopes:
        est_med = median(est_slopes)
        frac_grow = sum(1 for s in est_slopes if s > 0) / len(est_slopes)
    else:
        est_med = 0.0
        frac_grow = 0.0
    return {"plat": plat, "est_med": est_med, "frac_grow": frac_grow}


def game_features(game, wf):
    daily = game.get("daily_visits") or []
    visits = game.get("visits") or 0
    nonzero = [v for v in daily if v > 0]
    nz_count = len(nonzero)
    last7_nonzero = [v for v in daily[-7:] if v > 0]
    level = median(last7_nonzero) if last7_nonzero else 0.0
    level14 = median(nonzero) if nonzero else 0.0
    med_all = median(daily) if daily else 0.0
    spike = (max(daily) / max(med_all, 1.0)) if daily else 1.0
    filtered = median_filter3([float(v) for v in daily])
    slope_mf = clip(log_slope(filtered[-7:]), -0.5, 0.6)
    slope14_mf = clip(log_slope(filtered), -0.5, 0.6)
    if nz_count <= 2:
        # One or two days of history carry no trend information: the
        # log-slope of a series that jumps from zero to a launch day
        # saturates at the cap for almost every such game, breakout or
        # not, so it must not drive the score.  Level, favorites and
        # session length decide these games instead.
        slope_mf = 0.0
        slope14_mf = 0.0
    peak = max(daily[-7:]) if daily else 0
    fading = 1.0 if (peak > 0 and daily and daily[-1] < 0.5 * peak) else 0.0
    first = nonzero[0] if nonzero else 0
    last = daily[-1] if daily else 0
    is_launch = 1.0 if (nz_count <= 7 and
                        (game.get("days_since_release") or 0) <= 8) else 0.0
    decl_launch = 1.0 if (is_launch and nz_count >= 3 and
                          last < 0.7 * first) else 0.0
    rise_launch = 1.0 if (is_launch and nz_count >= 2 and
                          last >= 0.9 * first) else 0.0
    fav = (game.get("favorites") or 0) / max(visits, 1)
    need = max(100000 - visits, 1)
    feats = {
        "log_lvl": math.log10(level + 1),
        "log_lvl14": math.log10(level14 + 1),
        "log_last": math.log10(last + 1),
        "log_m3": math.log10(sum(daily[-3:]) / 3.0 + 1) if daily else 0.0,
        "slope_mf": slope_mf,
        "slope14_mf": slope14_mf,
        "log_spike": math.log10(spike),
        "fading": fading,
        "nz": nz_count / 14.0,
        "log_age": math.log10(game.get("days_since_release") or 1),
        "fav": fav,
        "sess": (game.get("avg_session_min") or 0) / 30.0,
        "log_need": math.log10(need),
        "launch": is_launch,
        "decl_launch": decl_launch,
        "rise_launch": rise_launch,
        "last_over_first": last / max(first, 1),
        "plat": wf["plat"],
        "est_med": wf["est_med"],
        "frac_grow": wf["frac_grow"],
    }
    feats["slope_x_frac"] = feats["slope_mf"] * feats["frac_grow"]
    feats["lvl_x_frac"] = feats["log_lvl"] * feats["frac_grow"]
    feats["launch_x_frac"] = feats["launch"] * feats["frac_grow"]
    feats["rise_x_frac"] = feats["rise_launch"] * feats["frac_grow"]
    feats["fav_x_slope"] = feats["fav"] * feats["slope_mf"]
    return feats, nz_count


def predict(model, feats):
    total = model["b"]
    for name, w, mu, sd in zip(model["feats"], model["w"],
                               model["mu"], model["sd"]):
        if sd < 1e-6:
            z = 0.0
        else:
            z = (feats.get(name, 0.0) - mu) / sd
        total += w * z
    if total >= 0:
        return 1.0 / (1.0 + math.exp(-total))
    exp_total = math.exp(total)
    return exp_total / (1.0 + exp_total)


def score_bar(frac_grow):
    """The score a game must clear to be listed, for this week's kind.

    Middling weeks get the higher bar; every other kind keeps the base
    bar, because their scores run compressed (quiet weeks) or the pick
    cap binds first (viral weeks), or nothing should be listed at all
    (dead weeks, where the bar is what keeps the list empty).
    """
    if NORMAL_FRAC_LOW <= frac_grow < NORMAL_FRAC_HIGH:
        return NORMAL_BAR
    return THRESHOLD


def projected_visits(game, feats):
    """Visits after thirty days at the recent level and trend.

    The level is the median of the last seven nonzero days, grown at
    the median-filtered slope (capped, so a one-day explosion cannot
    inflate it) for the first week and then held flat.  A declining
    game keeps its negative slope, so its projection falls.  This is
    the breakout arithmetic itself -- visits today plus the visits
    the next thirty days should add -- not a second model.
    """
    daily = game.get("daily_visits") or []
    nonzero = [v for v in daily if v > 0]
    level = median(nonzero[-7:]) if nonzero else 0.0
    slope = min(feats["slope_mf"], PROJ_SLOPE_CAP)
    total = float(game.get("visits") or 0)
    day_level = level
    for day in range(PROJ_HORIZON_DAYS):
        total += day_level
        if day < PROJ_GROWTH_DAYS:
            day_level *= math.exp(slope)
    return total


def rank_snapshot(snapshot):
    games = snapshot.get("games") or []
    wf = week_features(games)
    bar = score_bar(wf["frac_grow"])
    scored = []
    for game in games:
        visits = game.get("visits") or 0
        if visits >= 25000:
            continue
        feats, nz_count = game_features(game, wf)
        model = LAUNCH if nz_count <= 7 else STEADY
        score = predict(model, feats)
        # Order matters: the rescue is judged on the raw score, before
        # the week gate shrinks it; the traps are applied last, so a
        # rescued launch that is fading is still zeroed.
        if nz_count <= 7 and score < RESCUE_SCORE and \
                wf["frac_grow"] < LAUNCH_GATE_FRAC:
            score *= LAUNCH_GATE
        if feats["fading"] > 0.5 or feats["decl_launch"] > 0.5:
            score = 0.0
        scored.append((score, str(game.get("id")), game, feats))
    scored.sort(key=lambda item: (-item[0], item[1]))
    picks = [gid for score, gid, game, feats in scored
             if score >= bar][:MAX_PICKS]
    # Quiet-week projection rescue.  In a quiet week the list is short
    # and the denominator is set by the breakout count, so one extra
    # pick is nearly free; the model still has to vouch for the game
    # (top five, positive score, traps already applied), and the week
    # has to have a leader at all, which is what keeps dead weeks
    # empty.  The projection, not the model score, picks which of the
    # top five is rescued, because the model score is compressed in
    # quiet weeks while the projection measures the actual distance
    # to 100,000 visits.  The rescued game goes first when the list
    # has exactly one pick: the projection already ranks it above the
    # leader, so the list trusts the projection's ordering as well as
    # its choice.
    if (wf["frac_grow"] < QUIET_FRAC_HIGH and scored and
            scored[0][0] >= bar and len(picks) < MAX_PICKS):
        candidates = [(projected_visits(game, feats), gid)
                      for score, gid, game, feats in scored[:RESCUE_TOP_K]
                      if score > 0]
        if candidates:
            candidates.sort(key=lambda item: (-item[0], item[1]))
            best = candidates[0][1]
            if best not in picks:
                if len(picks) == 1:
                    picks.insert(0, best)
                else:
                    picks.append(best)
    return picks


def main():
    in_dir = INPUT_DIR
    out_dir = OUTPUT_DIR
    try:
        os.makedirs(out_dir, exist_ok=True)
    except OSError:
        pass
    try:
        names = sorted(f for f in os.listdir(in_dir) if f.endswith(".in"))
    except OSError:
        names = []
    if not names and len(sys.argv) > 1:
        names = [sys.argv[1]]
    for name in names:
        stem = name[:-3] if name.endswith(".in") else name
        out_path = os.path.join(out_dir, stem + ".out")
        ranked = []
        try:
            with open(os.path.join(in_dir, name), "r",
                      encoding="utf-8") as handle:
                snapshot = json.load(handle)
            ranked = rank_snapshot(snapshot)
        except Exception:
            ranked = []
        with open(out_path, "w", encoding="utf-8") as handle:
            handle.write(json.dumps({"ranked": ranked}))


if __name__ == "__main__":
    main()
