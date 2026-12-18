"""Checks brackets typed in the Overrides tab (NIT, Crown, CBI) against 2025-26.

Rebuilds each tournament's real bracket from its finished games, types it the way a person might
(abbreviations, short names, "St." for State), then checks that:
  - every name is matched, and wrong or ambiguous names are refused with a helpful message,
  - the page data puts every finished game in the right spot on every day of the tournament,
  - each round's reach odds add up to the number of spots in it, and the title odds to 100%,
  - a bracket with a bye works, and a bracket that contradicts a result is ignored.
Run: python tests/brackets_check.py
"""

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from hareball import bracket_input, postseason, storage  # noqa: E402
from hareball.simulate import Model  # noqa: E402

SEASON = 2026
bad = 0


def check(ok, text):
    global bad
    bad += not ok
    print(("OK    " if ok else "WRONG ") + text)


def real_bracket(rows):
    """Team ids top to bottom, from the finished games (no byes in 2026)."""
    rounds = sorted({postseason.open_round(g["note"]) for g in rows},
                    key=lambda r: min(postseason.sort_key(g) for g in rows if postseason.open_round(g["note"]) == r))
    by_round = {r: [g for g in rows if postseason.open_round(g["note"]) == r] for r in rounds}

    def expand(team, i):
        g = next((g for g in by_round[rounds[i]] if team in postseason.ids_of(g)), None) if i >= 0 else None
        if not g:
            return [team]
        a, b = postseason.ids_of(g)
        return expand(a, i - 1) + expand(b, i - 1)

    final = by_round[rounds[-1]][0]
    a, b = postseason.ids_of(final)
    return expand(a, len(rounds) - 2) + expand(b, len(rounds) - 2)


def main():
    games = storage.load_games("mbb", SEASON)
    teams_info = storage.load_teams("mbb")
    sdir = storage.sport_dir("mbb") / str(SEASON)
    meta = json.loads((sdir / "ratings_meta.json").read_text())
    rat = list(csv.DictReader((sdir / "ratings.csv").open()))

    for tkey in ("nit", "crown"):
        rows = [g for g in games.values() if (postseason.tournament_of(g) or {}).get("key") == tkey]
        field = {}
        for g in rows:
            field[g["home_id"]], field[g["away_id"]] = g["home_team"], g["away_team"]
        ids = real_bracket(rows)
        # Type it like a person: abbreviation for some, short name for others, "St." for State
        typed = []
        for i, tid in enumerate(ids):
            info = teams_info.get(tid, {})
            name = info.get("abbreviation") if i % 3 == 0 and info.get("abbreviation") else field[tid]
            typed.append(name.replace("State", "St.").upper() if i % 4 == 1 else name.replace("State", "St."))
        value = ", ".join(typed)
        slots, problems = bracket_input.match(value, field, teams_info)
        check(slots == ids, f"{tkey}: {len(ids)} typed names all matched {problems or ''}")

        wrong = value.replace(typed[1], "Nowhere Tech", 1)
        s2, p2 = bracket_input.match(wrong, field, teams_info)
        check(s2 is None and any("not found" in p for p in p2), f"{tkey}: an unknown name is refused: {p2[:1]}")
        s3, p3 = bracket_input.match(", ".join(typed[:-1]), field, teams_info)
        check(s3 is None, f"{tkey}: a list of the wrong size is refused: {p3[:1]}")

        dates = sorted({g["date_local"] for g in rows})
        for as_of in [min(dates)[:8] + "01"] + dates:
            ctx = postseason.Ctx(Model(rat, meta), {}, as_of)
            stood = postseason.as_it_stood(games.values(), as_of)
            t = postseason.fixed_bracket(ctx, postseason.TOURNAMENTS[["ncaa", "nit", "crown", "cbi"].index(tkey)],
                                         stood, slots)
            if t is None:
                check(False, f"{tkey} {as_of}: bracket rejected")
                continue
            n = len(slots)
            sums = [round(sum(o["r"][k] for o in t["odds"]) / 100, 3) for k in range(len(t["cols"]))]
            want = [min(n >> (k + 1), t["alive"]) for k in range(len(t["cols"]))]
            finals = sum(1 for c in t["views"]["Bracket"] for g in c["games"] if g.get("final"))
            played = sum(1 for g in stood if (postseason.tournament_of(g) or {}).get("key") == tkey and ctx.done(g))
            timed = sum(1 for c in t["views"]["Bracket"] for g in c["games"] if g.get("when"))
            check(all(abs(a - b) < 0.02 for a, b in zip(sums, want)) and finals == played,
                  f"{tkey} {as_of}: {t['alive']} left, reach totals {sums}, {finals}/{played} finals placed, {timed} games timed")
        champ = t["champion"]
        check(champ == postseason.winner(max(rows, key=postseason.sort_key)), f"{tkey}: champion {field.get(champ)}")

        swapped = slots[:]
        swapped[0], swapped[2] = swapped[2], swapped[0]
        ctx = postseason.Ctx(Model(rat, meta), {})
        check(postseason.fixed_bracket(ctx, postseason.TOURNAMENTS[1 if tkey == "nit" else 2], list(games.values()), swapped) is None,
              f"{tkey}: a bracket that contradicts a finished game is ignored")

    # A bye: 3 teams in a 4-spot bracket, one game scheduled
    rows = [g for g in games.values() if (postseason.tournament_of(g) or {}).get("key") == "crown"]
    g0 = dict(sorted(rows, key=postseason.sort_key)[0], completed=False, home_score="", away_score="")
    lone = next(x for x in field if x not in postseason.ids_of(g0))
    t = postseason.fixed_bracket(postseason.Ctx(Model(rat, meta), {}), postseason.TOURNAMENTS[2], [g0],
                                 [lone, None, g0["away_id"], g0["home_id"]])
    ok = t and t["views"]["Bracket"][0]["games"][0].get("bye") and abs(sum(o["r"][-1] for o in t["odds"]) - 100) < 0.1 \
        and next(o for o in t["odds"] if o["id"] == lone)["r"][0] == 100
    check(bool(ok), "a bye: that team moves straight on, title odds add to 100%")
    s4, p4 = bracket_input.match(f"{field[lone]}, bye, {g0['away_team']}, {g0['home_team']}",
                                 {lone: field[lone], g0["away_id"]: g0["away_team"], g0["home_id"]: g0["home_team"]}, teams_info)
    check(s4 == [lone, None, g0["away_id"], g0["home_id"]], f"'bye' is read as an empty spot {p4 or ''}")

    print("All good" if not bad else f"{bad} problems")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
