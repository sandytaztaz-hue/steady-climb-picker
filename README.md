# Steady-climb picker

A forecaster that names the small games most likely to reach 100,000
total visits within 30 days of a snapshot.

## How it works

For each game under 25,000 visits, the program estimates the chance
that its future daily rate covers the gap to 100,000 — that is, it
needs `(100000 - visits) / 30` visits a day on average over the next
month.

The estimate comes from the shape of the game's last two weeks:

- **Level.** The daily counts are first smoothed with a 3-day median
  window, which washes out one-day spikes, and the level is the median
  of the last three smoothed days.
- **Slope.** A log-linear slope is fitted to the last seven smoothed
  days. Steady climbers (roughly 0.10–0.20 in log terms per day) are
  the sweet spot; flat games rarely make it, and very steep slopes
  usually collapse — except in viral weeks, where they compound.
- **Growth multiplier.** The future daily rate is the level times a
  multiplier whose distribution depends on the slope band and on the
  week. The means and spreads were fitted on the kit's practice
  snapshots from each game's realised 30-day outcome divided by its
  level. The chance is the lognormal tail probability that the
  multiplier covers the gap.
- **Fresh launches.** Games a few days old have almost no history, so
  they are judged by their latest daily count and by the momentum
  inside the launch (first day to last day). A launch whose best day
  is already behind it fades; one still climbing can keep going. The
  momentum bonus is scaled by how many days of history exist, since a
  single day-to-day jump is mostly noise.
- **Peak discount.** A level that already nearly covers the gap is
  usually a peak-day spike, not a sustainable rate — in the practice
  data no game needing less than 1.5× its level broke out — so those
  chances are cut hard.
- **Age.** No game older than 60 days broke out in the practice data,
  so older games are skipped; within the window, older games sustain
  growth a little better.
- **Staying power.** The share of visits that became favorites and
  the average session length nudge the chance only slightly, as a
  tie-breaker between otherwise similar games.

## How many picks

The kind of week is read from the whole platform's drift: total daily
visits across all games, first day versus last day. Flat or falling
weeks have no breakouts, gentle rises are quiet weeks, moderate rises
are normal weeks, steep rises are viral weeks. The drift sets both the
multiplier table and the bar a game must clear, and caps the list:
two picks on quiet weeks, up to six on normal weeks, ten on viral
weeks. When no game clears the bar the answer is an empty list —
that is the correct answer on no-breakout weeks.

## Files

- `main.py` — the whole program, Python 3.13 standard library only.
  It reads every `<id>.in` file in `/input` and writes
  `/output/<id>.out` as `{"ranked": [...]}`.
- Deterministic, no randomness, about 0.05 s per case.

## Practice results (kit checker, bar 0.4)

12 of 13 cases pass. The one miss is a normal week whose breakouts
are mostly games that sat flat at snapshot time and only started
rising afterwards — nothing in the snapshot shows that. All three
no-breakout practice weeks come out empty (score 1.0).
