"""Step 5 of each run: simulate the rest of the season for every conference.

Writes data/<sport>/<season>/outlook_conf<id>.json for each conference with, for every team:
  seed   % of simulated seasons finishing in each spot (seed 1 first)
  rounds % of simulated seasons reaching each tournament round, then % winning it all
         (only for conferences whose tournament bracket has been added in formats.py)
  title  % sharing / winning outright the regular-season title
Only the current season is simulated; finished seasons are left alone.
Afterwards it saves today's clinches, eliminations and title odds for the Posting page's
"Conferences to watch" row (hareball/flags.py: watch_log.csv and title_odds.csv) and, on Mondays, picks
that week's Mid-Major Monday conferences (hareball/post_schedule.py: mid_major_monday.csv).
Run after the ratings step so the newest win chances are used.

To keep the hourly job quick with 30+ conferences, a conference is only worked out again when
something that matters has changed: a game was played, the schedule changed, or a remaining
game's win chance moved by at least SKIP_TOLERANCE. (Checking every outcome late in the season
can take a minute or two per conference.)
"""

import hashlib
import json
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hareball import conferences, config, flags, formats, outlook, post_schedule, posting, seasons, simulate, storage  # noqa: E402
from build_standings import load_conference_overrides, load_net_ranks, seasons_label_cache  # noqa: E402

SKIP_TOLERANCE = 0.01   # largest change in any remaining game's win chance that doesn't trigger a new run


def fingerprint(inputs, n):
    """What the outlook depends on, apart from small moves in win chances."""
    fmt = inputs["fmt"]
    key = {
        "n": n,
        "played": sorted((g["game_id"], g["hs"], g["as"]) for g in inputs["played"]),
        "left": sorted(g["game_id"] for g in inputs["remaining"]),
        "tourney": sorted(json.dumps(g, sort_keys=True) for g in inputs["tourney_games"]),
        "fmt": json.dumps(fmt["games"]) if fmt else "",
        "ratings": {t: round(v, 1) for t, v in sorted(inputs["base"].ratings.items())},
        "rules": json.dumps({k: v for k, v in vars(inputs["base"]).items()
                             if k in ("restart_always", "use_d1", "last_resort", "h2h_restart", "road_steps",
                                      "seed_walk", "unequal_games", "road_walk", "no_walk", "even_pool",
                                      "one_at_a_time", "h2h_all_pairs", "equal_games_stop", "below_h2h",
                                      "h2h_margin", "restart_when_two_remain")}, sort_keys=True)
                 + json.dumps(sorted(inputs["base"].ineligible)),   # tiebreaker rules and ineligible teams
        "code": 3,   # bump to force every conference to rerun after a change to the outlook code
    }
    return hashlib.sha1(json.dumps(key, sort_keys=True).encode()).hexdigest()[:16]


def build(key, sport, season, games, conf, as_of=None, n=outlook.DEFAULT_SIMS, old=None):
    """The outlook dict for one conference and season (as of today, or a past date for a preview).
    Returns (outlook, reused) where reused is True when the old outlook still holds."""
    seasons_label_cache[season] = seasons.label(sport, season)
    inputs = simulate.conference_inputs(key, sport, season, games, conf, net_ranks=load_net_ranks(key, season),
                                        overrides=load_conference_overrides(key), as_of=as_of)
    fp = fingerprint(inputs, n)
    if old and old.get("fp") == fp:
        before = {g["id"]: g["p"] for g in old.get("remaining") or []}
        if all(abs(before.get(g["game_id"], -1) - g["p_home"]) < SKIP_TOLERANCE for g in inputs["remaining"]):
            return old, True
    res = outlook.analyze(inputs, n_sims=n)
    res.update({"season": season, "conf_id": conf, "as_of": as_of or "", "fp": fp,
                "rounds": inputs["fmt"]["round_names"] if inputs["fmt"] else []})
    return res, False


def read(path):
    try:
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
    except ValueError:
        return None


def main():
    now = datetime.now(ZoneInfo(config.TIMEZONE))
    today = now.date()
    n = int(sys.argv[1]) if len(sys.argv) > 1 else outlook.DEFAULT_SIMS
    only = set(sys.argv[2].split(",")) if len(sys.argv) > 2 else None   # e.g. "7,23" to run just those
    for key, sport in config.SPORTS.items():
        if not sport.get("enabled"):
            continue
        # Preview of the late-season features on a past season (see outlook_preview in config.py)
        prev = sport.get("outlook_preview")
        if prev:
            pgames = storage.load_games(key, prev["season"])
            for conf in prev.get("conferences", []):
                path = storage.sport_dir(key) / str(prev["season"]) / f"outlook_preview_conf{conf}.json"
                old = read(path) or {}
                if old.get("as_of") != prev["as_of"]:   # built once per preview date (it never changes after)
                    res, _ = build(key, sport, prev["season"], pgames, conf, as_of=prev["as_of"], n=n)
                    path.write_text(json.dumps(res, separators=(",", ":")), encoding="utf-8")
                    print(f"[{sport['label']}] preview {prev['as_of']} conf {conf}: saved")
        season = seasons.current_season(sport, today)
        _, end = seasons.window(sport, season)
        if today > end:
            continue
        games = storage.load_games(key, season)
        if not games:
            continue
        label = seasons.label(sport, season)
        started_all, worked = time.time(), 0
        for conf in conferences.in_season(games.values()):
            if only and conf not in only:
                continue
            path = storage.sport_dir(key) / str(season) / f"outlook_conf{conf}.json"
            old = read(path)
            started = time.time()
            res, reused = build(key, sport, season, games, conf, n=n, old=old)
            name = conferences.name(conf, season)
            if reused:
                print(f"[{sport['label']}] {label} {name}: nothing changed, outlook kept")
                continue
            worked += 1
            how = f"all {res['outcomes']:,} outcomes checked" if res["exact"] else f"{n:,} seasons simulated"
            path.write_text(json.dumps(res, separators=(",", ":")), encoding="utf-8")
            print(f"[{sport['label']}] {label} {name} ({how}, {res['games_left']} games left, "
                  f"{time.time() - started:.1f}s)" + ("" if formats.tournament_format(key, conf, season) else " · no bracket yet"))
        print(f"[{sport['label']}] {label}: {worked} conference outlooks worked out in {time.time() - started_all:.0f}s")
        # Conferences to watch (Posting page): today's clinches, eliminations, locked brackets, title odds
        sdir = storage.sport_dir(key) / str(season)
        all_ol, fmts = {}, {}
        for conf in conferences.in_season(games.values()):
            ol = read(sdir / f"outlook_conf{conf}.json")
            if ol and "teams" in ol:
                all_ol[conf] = ol
                fmts[conf] = formats.tournament_format(key, conf, season)
        game_day = (now - timedelta(hours=posting.GAME_DAY_CUTOFF_HOUR)).date()
        added = flags.record(sdir, game_day.isoformat(), all_ol, fmts)
        print(f"[{sport['label']}] {label}: {added} new clinches/eliminations saved for Conferences to watch")
        if post_schedule.lock_monday(sdir, key, game_day, all_ol, now.strftime("%Y-%m-%d %I:%M %p")):
            print(f"[{sport['label']}] {label}: this week's Mid-Major Monday conferences saved")


if __name__ == "__main__":
    main()
