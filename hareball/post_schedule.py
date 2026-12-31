"""The weekly posting schedule (Posting page): which conference gets its regular posts on which day.

Each high-major conference has a fixed weekday, a day it plays few or no conference games (HIGH_MAJOR_DAYS).
Mid-Major Monday changes every week: the MONDAY_TOP strongest mid-major conferences (the rank on the
Conferences page: average Hareball rating of the teams) plus the closest title race among the rest (the
conference whose favorite has the lowest chance to win at least a share of the regular-season title).

The six are picked at the first update from 5 AM Central on Monday and saved to
data/<sport>/<season>/mid_major_monday.csv (lock_monday, called by scripts/simulate_season.py), so they
don't shift during the week. Until then the page shows who it would be right now.

Only conferences in the regular "title race" stage are picked, so not those already posted daily (Final
Scenarios or a conference tournament). Conferences with provisional rules (formats.PROVISIONAL_RULES: Pac-12,
UAC) count like any other (Taylor, 2026-12-31).
"""

import csv

from hareball import conferences, config

# Weekday (0 = Monday ... 6 = Sunday) -> conference ids (ESPN). Sunday is also Top 25 day; Saturday is open.
HIGH_MAJOR_DAYS = {
    "mbb": {6: ["23"],    # SEC
            1: ["4"],     # Big East
            2: ["8"],     # Big 12
            3: ["7"],     # Big Ten
            4: ["2"]},    # ACC
}
MONDAY_TOP = 5     # strongest mid-majors on Mid-Major Monday; the closest race makes one more

FIELDS = ["day", "order", "conf_id", "why", "favorite_id", "favorite_pct", "locked_at"]


def _read(path):
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def strength_order(ratings_rows, conf_ids):
    """Conference ids, best average team rating first (the rank on the Conferences page)."""
    em = {}
    for r in ratings_rows:
        if r.get("adj_em") not in (None, ""):
            em.setdefault(r["conf_id"], []).append(float(r["adj_em"]))
    return sorted(conf_ids, key=lambda c: (-(sum(em[c]) / len(em[c])) if c in em else 999, c))


def stage(outlook):
    """'race' (regular season), 'scenarios' (Final Scenarios are ready), 'tourney' (regular season over) or ''."""
    if not outlook or not outlook.get("teams"):
        return ""
    if not outlook.get("games_left"):
        return "tourney"
    return "scenarios" if outlook.get("scenarios") else "race"


def monday_picks(sport_key, strong, outlooks):
    """[{conf_id, why: 'rank' | 'race', favorite_id, favorite_pct}] as things stand now.
    strong: conference ids, strongest first; outlooks: {conf_id: outlook dict}."""
    high = set(config.SPORTS[sport_key].get("high_major", []))
    pool = []
    for c in strong:
        ol = outlooks.get(c)
        if c in high or stage(ol) != "race":
            continue
        fav = max(ol["teams"], key=lambda t: ol["teams"][t]["title"][0])
        pool.append({"conf_id": c, "why": "rank", "favorite_id": fav, "favorite_pct": ol["teams"][fav]["title"][0]})
    picks, rest = pool[:MONDAY_TOP], pool[MONDAY_TOP:]
    if rest:
        picks.append(dict(min(rest, key=lambda p: p["favorite_pct"]), why="race"))   # a tie goes to the stronger one
    return picks


def lock_monday(sdir, sport_key, day, outlooks, locked_at):
    """Save this week's Mid-Major Monday once. day: the game day (a date; it starts at 5 AM Central).
    Returns True if it was saved now."""
    path = sdir / "mid_major_monday.csv"
    rows = _read(path)
    if day.weekday() != 0 or any(r["day"] == day.isoformat() for r in rows):
        return False
    picks = monday_picks(sport_key, strength_order(_read(sdir / "ratings.csv"), sorted(outlooks)), outlooks)
    if not picks:
        return False
    rows += [dict(p, day=day.isoformat(), order=i + 1, locked_at=locked_at) for i, p in enumerate(picks)]
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    return True


def page_data(sdir, sport_key, season, strong, outlooks, team_name):
    """The schedule as the Posting page reads it."""
    def pick(p):
        return {"id": p["conf_id"], "why": p["why"], "fav": team_name(p["favorite_id"]), "pct": float(p["favorite_pct"])}
    mondays = {}
    for r in _read(sdir / "mid_major_monday.csv"):
        mondays.setdefault(r["day"], []).append(pick(r))
    return {"days": {str((d + 1) % 7): ids for d, ids in HIGH_MAJOR_DAYS.get(sport_key, {}).items()},  # 0 = Sunday
            "mondays": mondays,
            "now": [pick(p) for p in monday_picks(sport_key, strong, outlooks)],
            "names": {c: conferences.name(c, season) for c in strong},
            "stage": {c: stage(outlooks.get(c)) for c in strong}}
