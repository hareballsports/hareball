"""Conference names, page addresses and which conferences have their official rules added.

Every Division I conference gets a page (conference.html?c=<slug>). What a page can show depends on
what has been added for that conference in formats.py:
  - Official tiebreakers (OFFICIAL_TIEBREAKERS): ties are broken with the conference's own rules.
    Until they're added, ties use a stand-in procedure (the same steps as the Big Ten's:
    head-to-head, record against the standings top down, record against Division I, then
    Hareball rating), and the page says so.
  - Tournament bracket (TOURNAMENT_FORMATS): the Bracket tab and tournament odds appear.
    Until then the page shows standings, where each team can finish and regular-season title odds.
"""

import re

from . import formats

# Display names for ESPN conference ids. A conference id missing here shows ESPN's short code.
NAMES = {
    "1": "America East", "2": "ACC", "3": "A-10", "4": "Big East", "5": "Big Sky", "6": "Big South",
    "7": "Big Ten", "8": "Big 12", "9": "Big West", "10": "CAA", "11": "C-USA", "12": "Ivy",
    "13": "MAAC", "14": "MAC", "16": "MEAC", "18": "Missouri Valley", "19": "NEC", "20": "OVC",
    "21": "Pac-12", "22": "Patriot", "23": "SEC", "24": "SoCon", "25": "Southland", "26": "SWAC",
    "27": "Sun Belt", "29": "WCC", "30": "UAC", "44": "Mountain West", "45": "Horizon", "46": "ASUN",
    "49": "Summit", "62": "American",
}
# Longer names for page titles (missing = same as above)
FULL_NAMES = {
    "3": "Atlantic 10", "10": "Coastal Athletic Association", "11": "Conference USA", "12": "Ivy League",
    "16": "Mid-Eastern Athletic Conference", "19": "Northeast Conference", "20": "Ohio Valley",
    "22": "Patriot League", "24": "Southern Conference", "25": "Southland", "26": "Southwestern Athletic Conference",
    "29": "West Coast Conference", "30": "United Athletic Conference", "45": "Horizon League",
    "49": "Summit League", "62": "American Conference", "13": "Metro Atlantic (MAAC)", "14": "Mid-American (MAC)",
    "46": "Atlantic Sun (ASUN)", "18": "Missouri Valley Conference",
}
# Conferences that changed names: (conference id, last season with the old name) -> old name
OLD_NAMES = {("30", 2026): "WAC"}
OLD_FULL_NAMES = {("30", 2026): "Western Athletic Conference"}


def name(conf_id, season, fallback=""):
    conf_id = str(conf_id or "")
    for (cid, last), old in OLD_NAMES.items():
        if cid == conf_id and season <= last:
            return old
    return NAMES.get(conf_id, fallback or conf_id)


def full_name(conf_id, season):
    conf_id = str(conf_id or "")
    for (cid, last), old in OLD_FULL_NAMES.items():
        if cid == conf_id and season <= last:
            return old
    return FULL_NAMES.get(conf_id) or name(conf_id, season)


def slug(conf_id):
    """Page address part, e.g. 'big-ten' (conference.html?c=big-ten). Fixed per id so links never break."""
    return re.sub(r"[^a-z0-9]+", "-", NAMES.get(str(conf_id), str(conf_id)).lower()).strip("-")


def in_season(games):
    """Conference ids with Division I members in a season's games."""
    out = set()
    for g in games:
        for s in ("home", "away"):
            cid = g.get(f"{s}_conf_id")
            if cid and g.get(f"{s}_d1"):
                out.add(cid)
    return sorted(out, key=lambda c: int(c) if c.isdigit() else 999)


def official_tiebreakers(sport_key, conf_id):
    """Where this conference's official tiebreakers come from, or '' if they haven't been added yet."""
    return formats.OFFICIAL_TIEBREAKERS.get(sport_key, {}).get(str(conf_id), "")
