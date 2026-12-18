"""Brackets you type in the Overrides tab for tournaments ESPN gives no bracket for (NIT, Crown, CBI).

One Overrides row per tournament: sport = mbb, game_id blank, field = bracket_nit (or bracket_crown,
bracket_cbi), value = the teams from the top of the bracket to the bottom, separated by commas, with
"bye" for an empty spot. Teams next to each other play first; the winners of the first two games
meet, and so on. Example for 8 teams: "Auburn, SFA, Toledo, Kent State, ...".

How a name is matched to a team (no guessing past this):
  - ESPN's short name (Stephen F. Austin), full name (Stephen F. Austin Lumberjacks), abbreviation
    (SFA) or ESPN team id all work. Capitals, periods, apostrophes and "St."/"State"/"Saint" don't matter.
  - Only teams ESPN lists in that tournament's games count, so "Miami" can't become Miami (OH)
    unless both are in it.
  - A name that matches no team, or more than one, stops that bracket from being saved; the Status
    tab says which name and suggests the closest spellings. The page keeps its round-by-round view.
Once every name matches, the bracket is saved in data/<sport>/<season>/bracket_<key>.json and stays
there, so the Overrides row can be deleted. Changing the row later saves the new version.
"""

import difflib
import re

KEYS = ("nit", "crown", "cbi")


def norm(name):
    """Lowercase letters and digits only, with State/Saint/St. all written "st"."""
    s = str(name).lower().replace("&", " and ")
    s = re.sub(r"['’`]", "", s)
    s = re.sub(r"[.()\-]", " ", s)
    words = ["st" if w in ("state", "saint", "st") else w for w in s.split()]
    return " ".join(words)


def split_names(value):
    """The typed list: commas, semicolons or line breaks between names."""
    return [x.strip() for x in re.split(r"[,;\n]+", value or "") if x.strip()]


def spellings(tid, name, info):
    """Every way of writing a team that is accepted, as shown in the Status tab."""
    out = [name]
    for k in ("full_name", "abbreviation"):
        v = (info or {}).get(k)
        if v and v not in out:
            out.append(v)
    out.append(tid)
    return out


def match(value, field, teams_info):
    """Turn the typed list into team ids (None for a bye).

    field: {team_id: name} for the teams ESPN lists in the tournament.
    teams_info: rows of teams.csv by id (full name, abbreviation).
    Returns (slots, problems); slots is None when anything is wrong."""
    names = split_names(value)
    problems = []
    n = len(names)
    if n < 2 or n & (n - 1):
        problems.append(f"has {n} spots; a bracket needs 2, 4, 8, 16, 32 or 64 (fill empty spots with \"bye\")")
    lookup = {}
    for tid, name in field.items():
        for s in spellings(tid, name, teams_info.get(tid)):
            lookup.setdefault(norm(s), set()).add(tid)
    slots = []
    for raw in names:
        if norm(raw) == "bye":
            slots.append(None)
            continue
        hits = lookup.get(norm(raw), set())
        if len(hits) == 1:
            slots.append(next(iter(hits)))
            continue
        if hits:
            problems.append(f"'{raw}' could be " + " or ".join(sorted(field[t] for t in hits)) + "; use the full name")
        else:
            close = difflib.get_close_matches(norm(raw), list(lookup), n=3, cutoff=0.5)
            ids = []
            for c in close:
                ids += [t for t in lookup[c] if t not in ids]
            def show(t):
                abbr = (teams_info.get(t) or {}).get("abbreviation")
                return f"{field[t]} ({abbr})" if abbr else field[t]
            hint = ("Did you mean " + " or ".join(show(t) for t in ids[:3]) + "?") if ids else \
                "No team by that name is in ESPN's games for this tournament yet."
            problems.append(f"'{raw}' not found. {hint}")
        slots.append(None)
    real = [s for s in slots if s]
    dupes = sorted({field[s] for s in real if real.count(s) > 1})
    if dupes:
        problems.append("listed twice: " + ", ".join(dupes))
    missing = sorted(field[t] for t in field if t not in real)
    if missing and not problems:
        problems.append("ESPN also lists " + ", ".join(missing) + " in this tournament; add them to the bracket")
    for i in range(0, len(slots) - 1, 2):
        if names[i].lower() == "bye" and names[i + 1].lower() == "bye":
            problems.append(f"spots {i + 1} and {i + 2} are both byes")
    return (None if problems else slots), problems
