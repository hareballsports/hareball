"""Step 4 of each run: simulate the rest of the season for the focus conference (the Big Ten).

Writes data/<sport>/<season>/outlook_conf<id>.json with, for every team:
  seed   % of simulated seasons finishing in each spot (seed 1 first)
  rounds % of simulated seasons reaching each tournament round, then % winning it all
Only the current season is simulated; finished seasons are left alone.
Run after the ratings step so the newest win chances are used.
"""

import json
import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hareball import config, seasons, simulate, storage  # noqa: E402
from build_standings import load_conference_overrides, load_net_ranks, seasons_label_cache  # noqa: E402


def main():
    now = datetime.now(ZoneInfo(config.TIMEZONE))
    today = now.date()
    n = int(sys.argv[1]) if len(sys.argv) > 1 else simulate.DEFAULT_SIMS
    for key, sport in config.SPORTS.items():
        if not sport.get("enabled") or not sport.get("focus_conference_id"):
            continue
        conf = sport["focus_conference_id"]
        season = seasons.current_season(sport, today)
        _, end = seasons.window(sport, season)
        if today > end:
            continue
        games = storage.load_games(key, season)
        if not games:
            continue
        seasons_label_cache[season] = seasons.label(sport, season)
        started = time.time()
        inputs = simulate.conference_inputs(key, sport, season, games,
                                            net_ranks=load_net_ranks(key, season),
                                            overrides=load_conference_overrides(key))
        res = simulate.run(inputs, n=n)
        pct = lambda c: round(100 * c / n, 1)  # noqa: E731
        out = {
            "season": season, "conf_id": conf, "sims": n,
            "games_left": len(inputs["remaining"]),
            "updated": now.strftime("%Y-%m-%d %I:%M %p"),
            "rounds": inputs["fmt"]["round_names"] if inputs["fmt"] else [],
            "teams": {t: {"seed": [pct(c) for c in res["seed_counts"][t]],
                          "rounds": [pct(c) for c in res["round_counts"][t]]}
                      for t in sorted(res["seed_counts"])},
        }
        path = storage.sport_dir(key) / str(season) / f"outlook_conf{conf}.json"
        old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
        if old and {k: v for k, v in old.items() if k != "updated"} == {k: v for k, v in out.items() if k != "updated"}:
            print(f"[{sport['label']}] outlook unchanged")
            continue
        path.write_text(json.dumps(out, indent=1), encoding="utf-8")
        print(f"[{sport['label']}] {seasons.label(sport, season)}: {n:,} seasons simulated "
              f"({len(inputs['remaining'])} conference games left) in {time.time() - started:.0f}s")


if __name__ == "__main__":
    main()
