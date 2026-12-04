"""Rank the games most likely to reach 100,000 visits in 30 days.

Idea: a game's future daily rate is its current smoothed daily level
times a growth multiplier. The multiplier's distribution depends on the
shape of the last two weeks (steady climb, fresh launch, one-day spike,
flat) and on how the whole platform is drifting that week. A game is
picked when the chance its multiplier covers the gap to 100,000 clears
a bar set for the week's kind; when no game clears it, the answer is
an empty list.
"""
import json
import math
import os
import statistics

IN_DIR = os.environ.get("RADAR_IN", "/input")
OUT_DIR = os.environ.get("RADAR_OUT", "/output")

# (mean, sd) of log future-multiplier, by week kind and slope band.
# Fitted on the kit's practice snapshots from each game's realised
# 30-day outcome divided by its smoothed level.
MU = {
    "none": {"neg": (-0.41, 0.50), "low": (0.02, 0.46), "mid": (-0.50, 0.60),
             "high": (-0.61, 0.80), "vhigh": (-1.50, 0.70)},
    "quiet": {"neg": (-0.40, 0.59), "low": (0.47, 0.58), "mid": (0.73, 0.59),
              "high": (-1.00, 0.80), "vhigh": (-1.50, 0.70)},
    "normal": {"neg": (-0.30, 0.79), "low": (0.50, 0.57), "mid": (1.05, 0.67),
               "high": (-0.30, 1.00), "vhigh": (-1.50, 0.70)},
    "viral": {"neg": (-0.08, 0.93), "low": (0.61, 0.83), "mid": (1.23, 0.94),
              "high": (1.74, 1.03), "vhigh": (-1.50, 0.70)},
}
# Fresh launches (few nonzero days): judged by recent level only, with a
# wide spread because some launches explode and most fade.
LAUNCH = {"none": (-0.40, 0.59), "quiet": (-0.09, 0.83),
          "normal": (-0.01, 1.06), "viral": (0.25, 1.30)}
BAR = {"none": 0.55, "quiet": 0.18, "normal": 0.20, "viral": 0.12}
CAP = {"none": 2, "quiet": 2, "normal": 6, "viral": 10}


def kind_of(drift):
    if drift < 0.08:
        return "none"
    if drift < 0.30:
        return "quiet"
    if drift < 0.70:
        return "normal"
    return "viral"


def smooth(d):
    return [statistics.median(d[max(0, i - 1):min(len(d), i + 2)])
            for i in range(len(d))]


def slope_of(s):
    ys = [math.log(max(x, 1)) for x in s[-7:]]
    n = len(ys)
    mx = (n - 1) / 2.0
    my = sum(ys) / n
    den = sum((i - mx) ** 2 for i in range(n))
    if den == 0:
        return 0.0
    return sum((i - mx) * (y - my) for i, y in enumerate(ys)) / den


def band(slope):
    if slope < 0.02:
        return "neg"
    if slope < 0.10:
        return "low"
    if slope < 0.20:
        return "mid"
    if slope < 0.35:
        return "high"
    return "vhigh"


def chance(need, level, mu, sd):
    if level <= 0 or need <= 0:
        return 0.0
    ratio = need / level
    z = (math.log(ratio) - mu) / (sd * math.sqrt(2.0))
    p = 0.5 * math.erfc(z)
    # A level that already nearly covers the gap is a peak-day spike, not
    # a sustainable rate: in the practice data no game with ratio under
    # 1.5 broke out, so discount those hard.
    if ratio < 1.5:
        p *= 0.1
    elif ratio < 2.0:
        p *= 0.6
    return p


def score_game(g, kind):
    d = g["daily_visits"]
    visits = g["visits"]
    age = g["days_since_release"]
    if age > 60 or visits >= 25000:
        return 0.0
    need = (100000 - visits) / 30.0
    nz = sum(1 for x in d if x > 0)
    if nz == 0:
        return 0.0
    fav = g["favorites"] / visits if visits else 0.0
    sess = g["avg_session_min"]
    # Small staying-power nudge, never the main signal.
    nudge = max(-0.08, min(0.08, 0.25 * (fav - 0.07)))
    nudge += max(-0.05, min(0.05, 0.005 * (sess - 15.0)))
    if age <= 6 or nz <= 5:
        nzvals = [x for x in d if x > 0]
        level = nzvals[-1]
        # Momentum inside the launch: a launch still climbing day to day
        # keeps growing; one whose best day is already behind it fades.
        if len(nzvals) >= 2 and nzvals[0] > 0:
            lslope = math.log(nzvals[-1] / nzvals[0]) / (len(nzvals) - 1)
        else:
            lslope = 0.0
        mu, sd = LAUNCH[kind]
        # One day-to-day jump is mostly noise; a climb sustained over
        # several days is real momentum, so scale the bonus by history.
        mu += max(-1.0, min(1.3, 2.0 * lslope)) * (len(nzvals) - 1) / 4.0
        return chance(need, level, mu + nudge, sd)
    s = smooth(d)
    level = statistics.median(s[-3:])
    total = sum(d)
    spike = max(d) / total if total else 0.0
    mu, sd = MU[kind][band(slope_of(s))]
    # Older games (up to the 60-day ceiling) sustain growth better.
    mu += max(-0.25, min(0.25, 0.01 * (age - 30)))
    if spike >= 0.35:
        mu -= 1.2
    elif spike >= 0.25:
        mu -= 0.3
    return chance(need, level, mu + nudge, sd)


def rank(snapshot):
    games = snapshot["games"]
    first = sum(g["daily_visits"][0] for g in games if g["daily_visits"])
    last = sum(g["daily_visits"][-1] for g in games if g["daily_visits"])
    kind = kind_of((last - first) / first if first else 0.0)
    scored = []
    for g in games:
        p = score_game(g, kind)
        if p >= BAR[kind]:
            scored.append((-p, g["id"]))
    scored.sort()
    return [gid for _, gid in scored[:CAP[kind]]]


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    for name in sorted(os.listdir(IN_DIR)):
        if not name.endswith(".in"):
            continue
        with open(os.path.join(IN_DIR, name), encoding="utf-8") as f:
            snapshot = json.load(f)
        picks = rank(snapshot)
        out = os.path.join(OUT_DIR, name[:-3] + ".out")
        with open(out, "w", encoding="utf-8") as f:
            f.write(json.dumps({"ranked": picks}))


if __name__ == "__main__":
    main()
