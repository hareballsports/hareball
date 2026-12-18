"""Check the postseason odds on last season's tournaments, at several points along the way.

For the NCAA Tournament, the chances must add up the way a bracket does: 64 teams reach the
first round, 32 the second, ... 1 champion (counting only the teams still alive, so a round already
reached adds up to the number left). The NIT and Crown title odds, once shown, must add to 100%. Run: python tests/postseason_check.py
"""

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from hareball import postseason, storage  # noqa: E402
from hareball.simulate import Model  # noqa: E402

SEASON = 2026
DATES = ["2026-03-15", "2026-03-17", "2026-03-20", "2026-03-22", "2026-03-29", "2026-04-04", "2026-04-07"]


def main():
    games = storage.load_games("mbb", SEASON)
    sdir = storage.sport_dir("mbb") / str(SEASON)
    meta = json.loads((sdir / "ratings_meta.json").read_text())
    bad = 0
    for as_of in DATES:
        snap = sdir / "ratings_history" / f"{as_of}.csv"
        rows = list(csv.DictReader(snap.open())) if snap.exists() else list(csv.DictReader((sdir / "ratings.csv").open()))
        ctx = postseason.Ctx(Model(rows, meta), {}, as_of)
        tours = postseason.build(ctx, postseason.as_it_stood(games.values(), as_of), {"final_four": "East-South"})
        n = next(t for t in tours if t["key"] == "ncaa")
        sums = [round(sum(o["r"][k] for o in n["odds"]) / 100, 3) for k in range(7)]
        want = [min(w, n["alive"]) for w in (64, 32, 16, 8, 4, 2, 1)]  # rounds already reached hold every team left
        ok = all(abs(a - b) < 0.02 for a, b in zip(sums, want))
        bad += not ok
        print(f"{as_of}: {n['alive']} of {n['field']} NCAA teams left, round totals {sums} {'OK' if ok else 'WRONG'}")
        for t in tours[1:]:
            if t["title_known"]:
                total = sum(o["title"] for o in t["odds"])
                ok = abs(total - 100) < 0.1
                bad += not ok
                print(f"    {t['name']}: title odds add to {total:.1f}% {'OK' if ok else 'WRONG'}")
    final = postseason.build(postseason.Ctx(Model(list(csv.DictReader((sdir / 'ratings.csv').open())), meta), {}),
                             list(games.values()))
    # The Final Four pairing saved from ESPN's bracket page, before the semifinals were set
    saved = json.loads((sdir / "ncaa_bracket.json").read_text())
    ctx = postseason.Ctx(Model(list(csv.DictReader((sdir / "ratings.csv").open())), meta), {}, "2026-03-20")
    n = postseason.build(ctx, postseason.as_it_stood(games.values(), "2026-03-20"),
                         {"_quarters": saved["quarters"], "_semis": saved["semis"]})[0]
    semis = n["views"]["Final Four"][0]["games"]
    got = [g["labels"] for g in semis]
    ok = n["pairing_known"] and got == [["East winner", "South winner"], ["West winner", "Midwest winner"]] \
        and all(g["when"] for g in semis)
    bad += not ok
    print("Saved Final Four pairing:", got, "OK" if ok else "WRONG")
    champs = {t["key"]: t["champion"] for t in final}
    print("Champions:", champs)
    bad += champs.get("ncaa") != "130"  # Michigan won the 2026 NCAA Tournament
    print("All good" if not bad else f"{bad} problems")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
