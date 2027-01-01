"""Check that clinch/elimination marks are never wrong, using last season (2025-26).

For every day of conference play: the safe win-count bounds must contain the real final spot,
and late in the season (12 or fewer games left) every exact possible-range must sit inside the
bounds and contain the real final spot. Run: python tests/outlook_check.py
"""

import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from hareball import conferences, config, formats, outlook, simulate, storage  # noqa: E402
from build_standings import load_conference_overrides  # noqa: E402


# The MEAC and NEC each had a barred team in 2025-26; the Ivy and ACC leave teams out of their tournaments
CONFS = {"7": "Big Ten", "16": "MEAC", "19": "NEC", "12": "Ivy", "2": "ACC"}


def check_marks(key, sport, games, ov, conf):
    """One conference, day by day. Returns (problems, days, days with every outcome counted)."""
    final = simulate.conference_inputs(key, sport, 2026, games, conf, overrides=ov)["base"]
    real = {t: i for i, t in enumerate(final.order())}
    bad, days, exact_days = [], 0, 0
    d = date(2025, 12, 1)
    while d <= date(2026, 3, 8):
        inp = simulate.conference_inputs(key, sport, 2026, games, conf, overrides=ov, as_of=d.isoformat())
        bounds, _ = outlook._bounds(inp["base"], inp["remaining"])
        for t, (lo, hi) in bounds.items():
            if not lo <= real[t] <= hi:
                bad.append((conf, d, t, "bounds", lo, hi, real[t]))
        if len(inp["remaining"]) <= (12 if conf == "7" else 8):
            res = outlook.analyze(inp, workers=1)
            exact_days += 1
            for t, v in res["teams"].items():
                lo, hi = v["possible"]
                if not (bounds[t][0] <= lo and hi <= bounds[t][1] and lo <= real[t] <= hi):
                    bad.append((conf, d, t, "exact", lo, hi, real[t]))
                for m in res["milestones"]:
                    mark = v["marks"].get(m["key"])
                    if t in res["barred"] and mark or mark == ("eliminated" if real[t] < m["n"] else "clinched"):
                        bad.append((conf, d, t, "mark", m["key"], mark, real[t]))
        days += 1
        d += timedelta(days=1)
    return bad, days, exact_days


def check_milestones(key, sport, games, ov, season):
    """Every conference: its tags come from its own bracket, and none is something every team gets."""
    bad, n = [], 0
    for conf in conferences.in_season(games.values()):
        inp = simulate.conference_inputs(key, sport, season, games, conf, overrides=ov)
        fmt, seeded = inp["fmt"], len(inp["base"].members) - len(inp["base"].ineligible)
        n += 1
        for m in formats.milestones(fmt, seeded):
            if m["n"] >= seeded:
                bad.append((season, conf, m["key"], "every team gets this"))
            if m["key"].startswith("bye") and not formats.entry_round(fmt, m["n"]) > (formats.entry_round(fmt, m["n"] + 1) or 0):
                bad.append((season, conf, m["key"], "not where a bye ends"))
    return bad, n


def main():
    key, sport = "mbb", config.SPORTS["mbb"]
    ov = load_conference_overrides(key)
    bad = []
    for season in (2026, 2027):
        games = storage.load_games(key, season)
        b, n = check_milestones(key, sport, games, ov, season)
        bad += b
        print(f"{season}: {n} conferences' clinch tags checked against their brackets: {len(b)} problems")
    games = storage.load_games(key, 2026)
    for conf, name in CONFS.items():
        b, days, exact_days = check_marks(key, sport, games, ov, conf)
        bad += b
        print(f"{name}: {days} days checked ({exact_days} with every outcome counted): {len(b)} problems")
    for b in bad[:5]:
        print(b)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
