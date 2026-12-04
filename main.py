import json, math, os

# Steady-climb picker: rank under-25k games by whether their plausible
# future daily rate can cover the gap to 100k visits over 30 days.
# A game's coverage is its robust current level times a growth
# multiplier, divided by the daily rate it needs. Level and growth are
# read off median-smoothed daily counts using medians, so a one-day
# spike cannot inflate either; histories dominated by one day are
# rejected outright. Age over 60 days never broke out in practice.
# Very young games are judged by recent level alone (a slope fitted
# to mostly zeros means nothing) and only ever fill leftover slots.
# Whole-platform drift sets the week kind and the pick count, and a
# flat week returns an empty list -- the correct answer when nothing
# breaks out. Favorites and session length are only a small tie-break.
DRIFT_EMPTY = 0.10
AGE_MAX = 60
SPIKE_GATE = 4.5
GROW_CAP = 0.35
MULT_CAP = 20.0
LAUNCH_MIN = 0.15
LAUNCH_MULT = 2.5
T_LAUNCH = 0.6
MAX_LAUNCH = 3


def med3(a):
    return [sorted(a[max(0, i - 1):i + 2])[len(a[max(0, i - 1):i + 2]) // 2]
            for i in range(len(a))]


def median(a):
    a = sorted(a)
    n = len(a)
    return a[n // 2] if n % 2 else (a[n // 2 - 1] + a[n // 2]) / 2


def scores(g):
    d = g["daily_visits"]
    if not d:
        return None, None
    s = med3(d)
    k = next((i for i, v in enumerate(s) if v > 0), None)
    if k is None:
        return None, None
    tail = s[k:]
    need = (100000 - g["visits"]) / 30.0
    tie = (1 + g["favorites"] / max(1, g["visits"])) * \
        (1 + min(g["avg_session_min"], 30.0) / 300.0)
    if len(tail) >= 7:
        if max(d) / max(1, sum(d) / len(d)) > SPIKE_GATE:
            return None, None
        h = len(tail) // 2
        wk = math.log(max(1.0, median(tail[h:])) /
                      max(1.0, median(tail[:h]))) / (len(tail) / 2.0)
        wk = max(0.0, min(GROW_CAP, wk))
        mult = min(math.exp(wk * 15.0), MULT_CAP)
        return median(s[-3:]) * mult / need * tie, None
    lvl = max(d[-1], median(s[-3:]))
    if lvl / need < LAUNCH_MIN:
        return None, None
    return None, lvl / need * LAUNCH_MULT * tie


def rank(data):
    gs = data["games"]
    first = sum(g["daily_visits"][0] for g in gs if g["daily_visits"])
    last = sum(g["daily_visits"][-1] for g in gs if g["daily_visits"])
    drift = (last - first) / max(1, first)
    if drift < DRIFT_EMPTY:
        return []
    if drift < 0.30:
        cap, thr = 3, 1.2
    elif drift < 0.70:
        cap, thr = 5, 1.0
    else:
        cap, thr = 10, 1.0
    steady, launch = [], []
    for g in gs:
        if g["visits"] >= 25000 or g["days_since_release"] > AGE_MAX:
            continue
        c, l = scores(g)
        if c is not None and c >= thr:
            steady.append((c, g["id"]))
        elif l is not None and l >= T_LAUNCH:
            launch.append((l, g["id"]))
    steady.sort(key=lambda t: (-t[0], t[1]))
    launch.sort(key=lambda t: (-t[0], t[1]))
    picks = [i for _, i in steady[:cap]]
    if drift >= 0.30 and len(picks) < cap:
        picks += [i for _, i in launch[:min(MAX_LAUNCH, cap - len(picks))]]
    return picks


def main():
    os.makedirs("/output", exist_ok=True)
    for name in sorted(os.listdir("/input")):
        if not name.endswith(".in"):
            continue
        with open(os.path.join("/input", name)) as f:
            data = json.load(f)
        with open(os.path.join("/output", name[:-3] + ".out"), "w") as f:
            json.dump({"ranked": rank(data)}, f)


if __name__ == "__main__":
    main()
