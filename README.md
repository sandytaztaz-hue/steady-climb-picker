# Steady-climb picker

Picks the small games most likely to reach 100,000 total visits within
30 days of the snapshot, likeliest first.

## Idea

A game breaks out when its plausible future daily rate covers the gap
to 100k over 30 days. For each game under 25,000 visits I estimate a
coverage score:

- **Level** — the median of the last three median-smoothed daily
  counts. Medians, not means, so one huge day cannot inflate the level.
- **Growth multiplier** — from the week-over-week change: the log ratio
  of the median of the second half of the game's (smoothed, nonzero)
  history to the median of the first half, spread over that span and
  capped. A steady climber's multiplier is what carries a modest level
  across the gap.
- **Coverage** — level times multiplier, divided by the daily rate the
  game needs. Favorites share and session length nudge the score only
  slightly, as a tie-break between otherwise similar games.

## Guards

- **Age** — games older than 60 days are skipped; none that old broke
  out in the practice snapshots.
- **Spikes** — a history where the biggest day is more than 4.5x the
  daily mean is rejected: a one-day explosion that fades does not
  break out, and smoothing alone cannot hide a spike sitting at the
  end of the window.
- **Launches** — games with under a week of nonzero history are judged
  by recent level alone, never by a slope fitted to zeros, and only
  ever fill leftover slots in busier weeks.
- **Week kind** — the whole platform's drift (total daily visits, first
  day vs last day) sets how many picks the week deserves: up to 3 on a
  gentle week, 5 on a moderate one, 10 on a steep one. A flat or
  falling week returns an empty list, which is the right answer when
  nothing breaks out.

## Practice results

Kit checker on the 13 practice cases: 12 pass their bar (mean score
about 0.71). The three no-breakout weeks all come out empty (score
1.0); the one miss is a normal week at 0.28, where the true breakouts
sat just below the cut and two were flat at snapshot time.

Runs in well under a second per case, standard library only,
deterministic.
