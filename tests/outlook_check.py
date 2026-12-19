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

from hareball import config, outlook, simulate, storage  # noqa: E402
from build_standings import load_conference_overrides  # noqa: E402


def main():
    key, sport = "mbb", config.SPORTS["mbb"]
    games = storage.load_games(key, 2026)
    ov = load_conference_overrides(key)
    final = simulate.conference_inputs(key, sport, 2026, games, "7", overrides=ov)["base"]
    real = {t: i for i, t in enumerate(final.order())}
    bad, days, exact_days = [], 0, 0
    d = date(2025, 12, 1)
    while d <= date(2026, 3, 8):
        inp = simulate.conference_inputs(key, sport, 2026, games, "7", overrides=ov, as_of=d.isoformat())
        bounds, _ = outlook._bounds(inp["base"], inp["remaining"])
        for t, (lo, hi) in bounds.items():
            if not lo <= real[t] <= hi:
                bad.append((d, t, "bounds", lo, hi, real[t]))
        if len(inp["remaining"]) <= 12:
            res = outlook.analyze(inp, workers=1)
            exact_days += 1
            for t, v in res["teams"].items():
                lo, hi = v["possible"]
                if not (bounds[t][0] <= lo and hi <= bounds[t][1] and lo <= real[t] <= hi):
                    bad.append((d, t, "exact", lo, hi, real[t]))
        days += 1
        d += timedelta(days=1)
    print(f"{days} days checked ({exact_days} with every outcome counted): {len(bad)} problems")
    for b in bad[:5]:
        print(b)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
