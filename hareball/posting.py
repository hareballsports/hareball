"""Shared rules for the Posting page (site/posting.html): ready-made social media graphics.

Two kinds of data come from here:
  - Today's Top Games is LOCKED each morning. The first data run at or after 5 AM Central picks the
    day's 10 best games by Hareball Watch Score and saves them, with their projected scores and
    win chances, to data/<sport>/<season>/top_games/<date>.csv. That file is never changed again,
    so the graphic doesn't shift during the day.
  - Upset Alerts: which finished games count as an upset (or a Stunner), used by build_site.py.

Watch Score is the viewing guide's: 70% team quality (average Hareball rank) + 30% closeness
(win chance near 50/50), compared to 2 decimals; ties go to the better average rank, then the
earlier tip-off. site/guide.html uses the same formula.
"""

import csv
from datetime import datetime, timedelta

from hareball import config

TOP_GAMES = 10                 # games on the Today's Top Games graphic
UPSET_MAX_CHANCE = 0.25        # winner's pregame chance at or below this = Upset Alert
STUNNER_MAX_CHANCE = 0.10      # below this = Stunner
UPSET_LOSER_MAX_RANK = 100     # ...and the loser was in the Hareball top 100 or AP ranked

DROP_STATUSES = {"Postponed", "Canceled", "Cancelled", "Removed from ESPN schedule"}
GAME_DAY_CUTOFF_HOUR = 5       # tips before 5 AM Central belong to the night before (as on the site)

TOP_FIELDS = ["order", "game_id", "watch_score", "away_rank", "home_rank", "away_pred", "home_pred",
              "home_win_prob", "locked_at"]


def _read_csv(path):
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _true(v):
    return v is True or str(v).strip().lower() in ("true", "1")


def start_local(g, tz):
    try:
        return datetime.strptime(f"{g['date_local']} {g['time_local']}", "%Y-%m-%d %I:%M %p").replace(tzinfo=tz)
    except (ValueError, KeyError):
        return None


def game_day(g, tz):
    st = start_local(g, tz)
    if st is None:
        return g.get("date_local", "")
    return (st - timedelta(hours=GAME_DAY_CUTOFF_HOUR)).date().isoformat()


def watch_score(away_rank, home_rank, home_wp, n_teams):
    avg = (away_rank + home_rank) / 2
    fav = max(home_wp, 1 - home_wp)
    quality = 100 * (1 - (avg - 1) / (n_teams - 1))
    closeness = 100 * (1 - abs(2 * fav - 1))
    return round(0.7 * quality + 0.3 * closeness, 2), avg


def lock_top_games(sdir, games, now, tz):
    """Save today's Top Games once, at the first run at or after 5 AM. Returns True if a file was written."""
    if now.hour < config.DAILY_REFRESH_HOUR:
        return False
    day = now.date()
    path = sdir / "top_games" / f"{day.isoformat()}.csv"
    if path.exists():
        return False
    # Ranks as of this morning = last night's frozen snapshot (the same ranks the Games page shows)
    snap = _read_csv(sdir / "ratings_history" / f"{(day - timedelta(days=1)).isoformat()}.csv")
    if not snap:
        return False
    ranks = {r["team_id"]: int(r["rank"]) for r in snap}
    n = len(snap)
    preds = {}
    for d in (day, day + timedelta(days=1)):   # after-midnight tips are saved under the next date
        for r in _read_csv(sdir / "predictions" / f"{d.isoformat()}.csv"):
            preds[r["game_id"]] = r
    scored = []
    for g in games.values():
        if game_day(g, tz) != day.isoformat() or g.get("status") in DROP_STATUSES:
            continue
        if not g.get("on_schedule", True) or not (g.get("home_d1") and g.get("away_d1")):
            continue
        p = preds.get(g["game_id"])
        ar, hr = ranks.get(g["away_id"]), ranks.get(g["home_id"])
        if not p or ar is None or hr is None or p.get("home_win_prob", "") == "":
            continue
        wp = float(p["home_win_prob"])
        ws, avg = watch_score(ar, hr, wp, n)
        scored.append((-ws, avg, start_local(g, tz) or now, g["game_id"],
                       {"game_id": g["game_id"], "watch_score": ws, "away_rank": ar, "home_rank": hr,
                        "away_pred": p.get("away_pred", ""), "home_pred": p.get("home_pred", ""),
                        "home_win_prob": wp}))
    if not scored:
        return False
    scored.sort(key=lambda x: x[:4])
    rows = [dict(x[4], order=i + 1, locked_at=now.strftime("%Y-%m-%d %I:%M %p"))
            for i, x in enumerate(scored[:TOP_GAMES])]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=TOP_FIELDS)
        w.writeheader()
        w.writerows(rows)
    return True


def upset_kind(winner_wp, loser_rank, loser_ap):
    """'upset', 'stunner' or None for a finished game, from the winner's locked pregame chance."""
    if winner_wp is None or winner_wp > UPSET_MAX_CHANCE:
        return None
    if not ((loser_rank is not None and loser_rank <= UPSET_LOSER_MAX_RANK) or loser_ap):
        return None
    return "stunner" if winner_wp < STUNNER_MAX_CHANCE else "upset"
