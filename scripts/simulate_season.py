"""Step 5 of each run: simulate the rest of the season for the focus conference (the Big Ten).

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

from hareball import config, outlook, seasons, simulate, storage  # noqa: E402
from build_standings import load_conference_overrides, load_net_ranks, seasons_label_cache  # noqa: E402


def build(key, sport, season, games, as_of=None, n=outlook.DEFAULT_SIMS):
    """The outlook dict for one season (as of today, or as of a past date for a preview)."""
    seasons_label_cache[season] = seasons.label(sport, season)
    inputs = simulate.conference_inputs(key, sport, season, games, net_ranks=load_net_ranks(key, season),
                                        overrides=load_conference_overrides(key), as_of=as_of)
    res = outlook.analyze(inputs, n_sims=n)
    res.update({"season": season, "conf_id": sport["focus_conference_id"], "as_of": as_of or "",
                "rounds": inputs["fmt"]["round_names"] if inputs["fmt"] else []})
    return res


def write_if_changed(path, out, label):
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
    if old == out:
        print(f"{label}: outlook unchanged")
        return
    path.write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
    print(f"{label}: outlook saved")


def main():
    now = datetime.now(ZoneInfo(config.TIMEZONE))
    today = now.date()
    n = int(sys.argv[1]) if len(sys.argv) > 1 else outlook.DEFAULT_SIMS
    for key, sport in config.SPORTS.items():
        if not sport.get("enabled") or not sport.get("focus_conference_id"):
            continue
        conf = sport["focus_conference_id"]
        # Preview of the late-season features on a past season (see PREVIEW in config.py)
        prev = sport.get("outlook_preview")
        if prev:
            path = storage.sport_dir(key) / str(prev["season"]) / f"outlook_preview_conf{conf}.json"
            old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
            if old.get("as_of") != prev["as_of"]:   # built once per preview date (it never changes after)
                games = storage.load_games(key, prev["season"])
                write_if_changed(path, build(key, sport, prev["season"], games, as_of=prev["as_of"], n=n),
                                 f"[{sport['label']}] preview {prev['as_of']}")
        season = seasons.current_season(sport, today)
        _, end = seasons.window(sport, season)
        if today > end:
            continue
        games = storage.load_games(key, season)
        if not games:
            continue
        started = time.time()
        res = build(key, sport, season, games, n=n)
        how = f"all {res['outcomes']:,} outcomes checked" if res["exact"] else f"{n:,} seasons simulated"
        path = storage.sport_dir(key) / str(season) / f"outlook_conf{conf}.json"
        write_if_changed(path, res, f"[{sport['label']}] {seasons.label(sport, season)} ({how}, "
                                    f"{res['games_left']} games left, {time.time() - started:.0f}s)")


if __name__ == "__main__":
    main()
