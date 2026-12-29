"""Step 1 of each run: download new ESPN data into the repository's data/ folder.

The workflow is started every 15 minutes all year, by the outside timer (cron-job.org) and by
GitHub's own schedule as a backup. This script decides what each start does:
  - Morning update: the first start at or after 5 AM Central, every day in season. Re-downloads the
    whole current-season schedule and the team list, then updates everything. If it is missed or
    fails, the next start does it.
  - During games: from a game's tip until it is final with its box score saved, look for new
    results. Update everything only when something changed; otherwise stop.
  - Selection Sunday evening: also look for the new brackets.
  - Any other time in season: stop within seconds.
  - Offseason: one full check on Monday at 5 AM (new schedules appear over the summer and fall).
  - Run workflow button: always updates. In the offseason it does a full check.
    Tick "full refresh" to re-download everything for every kept season.

If a later step of an update fails, the next start tries again (after three failures, once an hour).
Seasons are worked out from the date, so a new season starts on its own.
"""

import json
import os
import subprocess
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hareball import config, espn, posting, postseason, seasons, storage  # noqa: E402


def same_row(a, b, fields):
    if a is None or b is None:
        return False
    return all(str(a.get(k, "")) == str(b.get(k, "")) for k in fields)


def write_output(**values):
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as f:
            for k, v in values.items():
                f.write(f"{k}={v}\n")


def heartbeat(today):
    """Touch data/heartbeat.txt every few weeks so the repository never looks inactive."""
    path = storage.DATA_ROOT / "heartbeat.txt"
    try:
        last = date.fromisoformat(path.read_text(encoding="utf-8").split()[0])
    except (OSError, ValueError, IndexError):
        last = None
    if last is None or (today - last).days >= config.HEARTBEAT_DAYS:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"{today.isoformat()} last heartbeat (keeps GitHub's schedule switched on)\n",
                        encoding="utf-8")


# ESPN statuses that take a game off (or back onto) the schedule
OFF_STATUSES = {"Postponed", "Canceled", "Cancelled", "Suspended", "Forfeit"}
# Differences that don't call for an update on their own (they are saved with the next one)
MINOR_FIELDS = {"status", "tv", "venue"}


def real_change(old, new):
    """True when a game's change is worth an update: a final, a new time, a postponement...
    A game merely tipping off or reaching halftime is not."""
    if old is None or not same_row(old, new, [f for f in storage.GAME_FIELDS if f not in MINOR_FIELDS]):
        return True
    return old.get("status") != new.get("status") and bool(OFF_STATUSES & {old.get("status"), new.get("status")})


def games_on(games, boxed, failures, now):
    """True while any game has tipped off and isn't finished, or is final but its box score isn't in."""
    for g in games.values():
        start = posting.start_local(g, now.tzinfo)
        if (start is None or not start <= now < start + timedelta(hours=config.GAME_WATCH_HOURS)
                or not g.get("on_schedule", True) or g.get("status") in OFF_STATUSES):
            continue
        if not g["completed"]:
            return True
        if (g["home_d1"] and g["away_d1"] and g["game_id"] not in boxed
                and failures.get(g["game_id"], 0) < config.MAX_BOX_ATTEMPTS):
            return True
    return False


def selection_evening(now):
    """Selection Sunday from 4 PM Central (NCAA Tournament bracket, then the NIT and others).
    Some years a second Sunday matches too, which only costs a few extra looks."""
    return now.month == 3 and 10 <= now.day <= 18 and now.weekday() == 6 and now.hour >= 16


def sport_busy(key, sport, now):
    season = seasons.current_season(sport, now.date())
    boxed = {r["game_id"] for r in storage.load_box(key, season)} if sport.get("box_scores") else set()
    return (selection_evening(now) or
            games_on(storage.load_games(key, season), boxed, storage.load_state(key).get("box_failures", {}), now))


def site_behind():
    """True when the website isn't showing the newest saved data (its last publish failed)."""
    try:
        live = requests.get(f"{config.SITE_URL}/data/meta.json", params={"t": datetime.now().timestamp()},
                            timeout=20).json().get("version")
        head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    except (requests.RequestException, ValueError, OSError, subprocess.CalledProcessError):
        return False
    return bool(live) and live != head


def stop(message, first_of_hour):
    """End this start without an update. Once an hour, publish the site again if it fell behind."""
    print(message)
    behind = first_of_hour and site_behind()
    if behind:
        print("The website is missing the newest data, so it will be published again.")
    write_output(skip="true", changed="false", republish="true" if behind else "false")


def finish():
    """Run after every other step worked: this update is complete."""
    state = storage.load_run_state()
    state["unfinished"] = 0
    if (storage.load_run_summary() or {}).get("morning"):
        state["morning"] = storage.load_run_summary()["morning"]
    storage.save_run_state(state)


def update_sport(key, sport, *, full, schedule_refresh, today_espn, today_local, check=False, ahead=False):
    """Download what's needed for one sport. Returns (changed, report_rows).
    check: a look during games; small changes (a game tipping off) are neither saved nor counted.
    ahead: also look at every day left in the season (Selection Sunday)."""
    report = []
    state = storage.load_state(key)
    failures = state.setdefault("box_failures", {})
    if full:
        failures.clear()  # a full refresh retries every missing box score

    # ---- team list (refreshed with the full schedule)
    teams = storage.load_teams(key)
    old_teams = {k: dict(v) for k, v in teams.items()}
    conf_names = {}
    if full or schedule_refresh or not teams:
        fresh = espn.fetch_teams(sport)
        print(f"[{sport['label']}] ESPN lists {len(fresh)} teams")
        if len(fresh) >= 0.9 * len(teams) and fresh:
            for tid, t in fresh.items():
                t["conf_id"] = teams.get(tid, {}).get("conf_id", "")
                t["conference"] = teams.get(tid, {}).get("conference", "")
            teams = fresh
        else:
            print(f"[{sport['label']}] WARNING: team list looks wrong; keeping the saved one")
        conf_names = espn.fetch_conference_names(sport)
    d1_ids = set(teams)

    kept = seasons.kept_seasons(sport, today_local)
    current = kept[0]
    box_budget = config.BOX_SCORES_PER_RUN
    changed = False
    all_games = {}

    for season in kept:  # current season first
        start, end = seasons.window(sport, season)
        name = seasons.label(sport, season)
        games = storage.load_games(key, season)
        before = {gid: dict(g) for gid, g in games.items()}

        whole_season = not games or full or (season == current and schedule_refresh)
        if whole_season:
            days = list(seasons.all_days(start, end))
        elif season == current:
            last = end if ahead else today_espn
            days = [d for d in seasons.all_days(today_espn - timedelta(days=1), last) if start <= d <= end]
        else:
            days = []

        fetched_ok, seen = set(), set()
        for d in days:
            try:
                events = espn.fetch_day(sport, d)
            except RuntimeError as err:
                print(f"[{sport['label']}] WARNING: skipped {d}: {err}")
                continue
            fetched_ok.add(d)
            for ev in events:
                row = espn.parse_event(ev, season, d1_ids)
                if row["game_id"]:
                    games[row["game_id"]] = row
                    seen.add(row["game_id"])

        # A scheduled game that vanished from ESPN's full schedule was cancelled or merged:
        # keep the row but mark it so future simulations ignore it.
        if whole_season:
            for gid, g in games.items():
                if gid in seen or g["completed"] or not g.get("date_local"):
                    continue
                d = date.fromisoformat(g["date_local"])
                if d in fetched_ok and d + timedelta(days=1) in fetched_ok and g.get("on_schedule", True):
                    g["on_schedule"] = False
                    g["status"] = "Removed from ESPN schedule"

        new_finals = [gid for gid, g in games.items()
                      if g["completed"] and not (before.get(gid) or {}).get("completed")]
        games_changed = len(games) != len(before) or any(
            not same_row(before.get(gid), g, storage.GAME_FIELDS) for gid, g in games.items())
        if check:
            games_changed = any(real_change(before.get(gid), g) for gid, g in games.items())
        if games_changed:
            storage.save_games(key, season, games)
        if season == current and save_ncaa_bracket(key, sport, season, games):
            changed = True

        # ---- box scores for finished Division I vs Division I games
        added = removed = 0
        need = []
        box_report = []
        if sport.get("box_scores"):
            box_rows = storage.load_box(key, season)
            by_game = {}
            for r in box_rows:
                by_game.setdefault(r["game_id"], []).append(r)
            # If ESPN corrected a final score after we saved the box score, download it again
            for gid, rows in list(by_game.items()):
                g = games.get(gid)
                if not g:
                    continue
                for r in rows:
                    expected = g["home_score"] if r["team_id"] == g["home_id"] else g["away_score"]
                    if str(r["pts"]) != str(expected):
                        del by_game[gid]
                        removed += 1
                        break
            box_rows = [r for rows in by_game.values() for r in rows]

            need = [g for g in games.values()
                    if g["completed"] and g["home_d1"] and g["away_d1"]
                    and g["game_id"] not in by_game
                    and failures.get(g["game_id"], 0) < config.MAX_BOX_ATTEMPTS]
            need.sort(key=lambda g: g["date_local"], reverse=True)
            batch = need[:max(box_budget, 0)]
            box_budget -= len(batch)
            for g in batch:
                gid = g["game_id"]
                try:
                    box = espn.fetch_box(sport, gid)
                except RuntimeError:
                    box = None
                if not box or g["home_id"] not in box or g["away_id"] not in box:
                    failures[gid] = failures.get(gid, 0) + 1
                    continue
                for side, opp in (("home", "away"), ("away", "home")):
                    tid = g[f"{side}_id"]
                    row = {
                        "season": season, "game_id": gid, "date_local": g["date_local"],
                        "team_id": tid, "team": g[f"{side}_team"],
                        "opp_id": g[f"{opp}_id"], "opp": g[f"{opp}_team"],
                        "site": "N" if g["neutral_site"] else ("H" if side == "home" else "A"),
                        "conference_game": g["conference_game"], "periods": g["periods"],
                        "pts": g[f"{side}_score"], "opp_pts": g[f"{opp}_score"],
                    }
                    row.update({k: box[tid].get(k, "") for k in espn.BOX_STATS})
                    box_rows.append(row)
                failures.pop(gid, None)
                added += 1
            if added or removed:
                storage.save_box(key, season, box_rows)
            have = len({r["game_id"] for r in box_rows})
            gave_up = sum(1 for g in games.values() if failures.get(g["game_id"], 0) >= config.MAX_BOX_ATTEMPTS)
            box_report = [
                [f"{sport['label']} {name} box scores saved", have],
                [f"{sport['label']} {name} box scores still to download", max(len(need) - added, 0)],
                [f"{sport['label']} {name} box scores ESPN never provided", gave_up],
            ]

        changed = changed or games_changed or added > 0 or removed > 0
        all_games[season] = games
        finished = sum(1 for g in games.values() if g["completed"])
        report += [
            [f"{sport['label']} {name} games on file", len(games)],
            [f"{sport['label']} {name} games finished", finished],
            [f"{sport['label']} {name} newly final this run", len(new_finals) if before else 0],
        ] + box_report
        print(f"[{sport['label']}] {name}: {len(games)} games, {len(new_finals)} newly final, "
              f"{added} box scores added, {max(len(need) - added, 0)} still to download")

    storage.save_state(key, state)

    # ---- each team's conference, taken from its most recent game
    for season in sorted(all_games):
        for g in sorted(all_games[season].values(), key=lambda r: r["date_local"]):
            for side in ("home", "away"):
                tid, conf = g[f"{side}_id"], g[f"{side}_conf_id"]
                if tid in teams and conf:
                    teams[tid]["conf_id"] = conf
    for t in teams.values():
        if conf_names.get(t.get("conf_id", "")):
            t["conference"] = conf_names[t["conf_id"]]
    teams_changed = teams.keys() != old_teams.keys() or any(
        not same_row(old_teams.get(tid), t, storage.TEAM_FIELDS) for tid, t in teams.items())
    if teams_changed:
        storage.save_teams(key, teams)

    return changed or teams_changed, report


def save_ncaa_bracket(key, sport, season, games):
    """Once per season: read which regions meet in the Final Four from ESPN's bracket page.
    Only tried once ESPN lists seeded NCAA Tournament games, and never again once saved."""
    if not sport.get("ncaa_bracket"):
        return False
    path = storage.sport_dir(key) / str(season) / "ncaa_bracket.json"
    if path.exists():
        return False
    if not any((postseason.tournament_of(g) or {}).get("key") == "ncaa" and str(g.get("home_seed", "")).strip()
               for g in games.values()):
        return False
    found = espn.fetch_ncaa_bracket(sport, season)
    if not found:
        print(f"[{sport['label']}] NCAA bracket page not readable yet; will try again next run")
        return False
    saved = datetime.now(ZoneInfo(config.TIMEZONE)).strftime("%Y-%m-%d %H:%M")
    path.write_text("{\n" + f'  "season": {season},\n  "saved": "{saved}",\n'
                    + f'  "semis": {json.dumps(found["semis"])},\n  "quarters": [\n'
                    + ",\n".join("    " + json.dumps(q) for q in found["quarters"]) + "\n  ]\n}\n")
    print(f"[{sport['label']}] Saved the NCAA Tournament bracket order (Final Four pairing)")
    return True


def main():
    full = os.environ.get("FULL_REFRESH", "").lower() == "true"
    timer = os.environ.get("TIMER", "").lower() == "true"
    manual = os.environ.get("GITHUB_EVENT_NAME", "") == "workflow_dispatch" and not timer
    now = datetime.now(ZoneInfo(config.TIMEZONE))
    today_local = now.date()
    today_espn = datetime.now(ZoneInfo(config.ESPN_DAY_TIMEZONE)).date()
    first_of_hour = now.minute < 15

    sports = {k: s for k, s in config.SPORTS.items() if s.get("enabled")}
    active = {k: seasons.in_season(s, today_local) for k, s in sports.items()}
    state = storage.load_run_state()

    # Is today's morning update (in the offseason: Monday's check) still to be done?
    morning = (now.hour >= config.DAILY_REFRESH_HOUR and state.get("morning") != today_local.isoformat()
               and (any(active.values()) or now.weekday() == config.OFFSEASON_WEEKDAY))
    unfinished = state.get("unfinished", 0)     # updates in a row that failed partway
    check = False
    if not (full or manual):
        if unfinished >= 3 and not first_of_hour:
            return stop("The last updates failed; trying again at the top of the hour.", first_of_hour)
        if not (morning or unfinished):
            busy = {k for k, s in sports.items() if active[k] and sport_busy(k, s, now)}
            if not busy:
                return stop("No games on and today's morning update is done: nothing to do."
                            if any(active.values()) else "Offseason: nothing to do until Monday morning.", first_of_hour)
            check = True
            sports = {k: s for k, s in sports.items() if k in busy}

    any_changed = False
    summary = {"last_run": now.strftime("%Y-%m-%d %I:%M %p %Z"), "sports": {},
               "morning": today_local.isoformat() if morning else ""}

    for key, sport in sports.items():
        if not (active[key] or full or manual or morning):
            continue
        # Full current-season schedule: every morning in season; on every run offseason
        schedule_refresh = morning or not active[key]
        if full:
            run_type = "full refresh (manual)"
        elif not active[key]:
            run_type = "offseason check"
        elif morning:
            run_type = "morning update"
        elif check:
            run_type = "update during games"
        else:
            run_type = "manual update" if manual else "retry of an unfinished update"
        missing = [s for s in seasons.kept_seasons(sport, today_local) if not storage.load_games(key, s)]
        if missing and not full:
            run_type += " + first download of " + ", ".join(seasons.label(sport, s) for s in missing)
        print(f"[{sport['label']}] {run_type}, current season {seasons.label(sport, seasons.current_season(sport, today_local))}")
        try:
            changed, report = update_sport(key, sport, full=full, schedule_refresh=schedule_refresh,
                                           today_espn=today_espn, today_local=today_local,
                                           check=check, ahead=active[key] and selection_evening(now))
        except Exception:       # some files may be saved already, so make the next start finish the job
            storage.save_run_state(dict(state, unfinished=unfinished + 1))
            raise
        any_changed = any_changed or changed
        summary["sports"][key] = {"run_type": run_type, "changed": changed, "report": report}

    if check and not any_changed:
        return stop("Games are on, but nothing new yet.", first_of_hour)

    heartbeat(today_local)
    state["unfinished"] = unfinished + 1        # back to 0 once every later step has worked (see finish)
    storage.save_run_state(state)
    storage.save_run_summary(summary)
    write_output(skip="false", changed="true" if any_changed else "false", republish="false")
    print("Done. Anything changed:", any_changed)


if __name__ == "__main__":
    finish() if "--finish" in sys.argv else main()
