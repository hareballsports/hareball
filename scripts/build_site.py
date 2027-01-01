"""Step 8 of each run (the Publish website workflow): the small data files the website reads.

Everything the site shows comes from the CSV files in data/. This script turns them into
JSON files under site/data/, which the GitHub Pages deploy publishes along with the pages.
Nothing here is saved back to the repository: the files are rebuilt from data/ on every run.

  site/data/meta.json                         seasons, the default season, when the data was updated
  site/data/<sport>/<season>/rankings.json    ratings (final for finished seasons)
  site/data/<sport>/<season>/conf<id>.json    each conference's standings, bracket, outlook (final for past seasons)
  site/data/<sport>/<season>/conferences.json  the Conferences page: one card per conference + team ratings for the boxplot
  site/data/<sport>/<season>/days.json        every game day with its game count
  site/data/<sport>/<season>/days/<date>.json every game that day with predictions and results
  site/data/<sport>/<season>/stat_ranks.json  every team in national order for each team stat (team posts)
  site/data/<sport>/<season>/postseason.json  NCAA Tournament, NIT, Crown, CBI brackets and odds
  site/data/<sport>/<season>/posting.json     the Posting page: locked Top Games, upsets, Sunday Top 25s,
                                              conference tournament brackets/champions, Conferences to watch
                                              (weekly schedule and flags)

Finished seasons stay in the season picker for good, using their final ratings.csv.
"""

import csv
import json
import shutil
import subprocess
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hareball import conferences, config, flags, formats, post_schedule, posting, postseason, publish, seasons, simulate, storage, titles  # noqa: E402
from hareball.simulate import Model  # noqa: E402
from hareball.standings import is_conference_game, is_own_tourney  # noqa: E402
import site_teams  # noqa: E402  (same folder)
from build_standings import load_conference_overrides, load_net_ranks, seasons_label_cache  # noqa: E402  (same folder)

LOCAL = ZoneInfo(config.TIMEZONE)
UTC = ZoneInfo("UTC")
SITE_DATA = storage.ROOT / "site" / "data"

# Games that start before this hour (Central) belong to the previous night's slate,
# so a 10 PM Pacific tip stays with that evening's games.
GAME_DAY_CUTOFF_HOUR = 5

# Conference names live in hareball/conferences.py; the high-major list is a setting in config.py
HIGH_MAJOR_IDS = set(config.SPORTS["mbb"].get("high_major", []))

DROP_STATUSES = {"Postponed", "Canceled", "Cancelled", "Removed from ESPN schedule"}


def conf_name(conf_id, season, fallback=""):
    return conferences.name(conf_id, season, fallback)


def read_csv(path):
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def is_true(v):
    return v is True or str(v).strip().lower() in ("true", "1")


def num(v, cast=float):
    try:
        return cast(v)
    except (TypeError, ValueError):
        return None


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")


def start_local(g):
    try:
        return datetime.strptime(f"{g['date_local']} {g['time_local']}", "%Y-%m-%d %I:%M %p").replace(tzinfo=LOCAL)
    except (ValueError, KeyError):
        return None


def game_day(g):
    """The slate a game belongs to (late-night tips stay with the evening before)."""
    st = start_local(g)
    if st is None:
        return g.get("date_local", "")
    return (st - timedelta(hours=GAME_DAY_CUTOFF_HOUR)).date().isoformat()


def long_date(d):
    return f"{d.strftime('%A, %B')} {d.day}"


# ---------------------------------------------------------------- rankings

def season_conferences(games):
    """Each team's conference that season, from its own games (teams switch conferences over the years)."""
    counts = {}
    for g in games.values():
        for s in ("home", "away"):
            tid, cid = g.get(f"{s}_id"), g.get(f"{s}_conf_id")
            if tid and cid:
                counts.setdefault(tid, {}).setdefault(cid, 0)
                counts[tid][cid] += 1
    return {t: max(c, key=c.get) for t, c in counts.items()}


def rankings_json(key, season, final, games):
    sdir = storage.sport_dir(key) / str(season)
    rows = read_csv(sdir / "ratings.csv")
    confs = season_conferences(games)
    meta_path = sdir / "ratings_meta.json"
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    teams = []
    for r in rows:
        teams.append({
            "rk": num(r["rank"], int), "id": r["team_id"], "team": r["team"],
            "conf": conf_name(confs.get(r["team_id"], r["conf_id"]), season, r.get("conference", "")),
            "cs": conferences.slug(confs.get(r["team_id"], r["conf_id"])),
            "w": num(r["d1_w"], int), "l": num(r["d1_l"], int),
            "em": num(r["adj_em"]), "o": num(r["adj_o"]), "d": num(r["adj_d"]), "t": num(r["adj_t"]),
            "prov": (not final) and is_true(r.get("provisional")),
        })
    for k, rev in (("o", True), ("d", False), ("t", True)):
        for i, t in enumerate(sorted(teams, key=lambda x: (x[k] is None, -(x[k] or 0) if rev else (x[k] or 0)))):
            t[k + "rank"] = i + 1
    return {"season": season, "final": final, "published": bool(meta.get("published", final)),
            "publish_date": meta.get("publish_date", ""), "teams": teams}


def through_line(games):
    """'through 18 of 40 games on Wednesday, Dec. 2' for the latest day with a finished game."""
    by_day = {}
    for g in games.values():
        if not (g.get("home_d1") and g.get("away_d1")) or g.get("status") in DROP_STATUSES:
            continue
        if not g.get("on_schedule", True):
            continue
        by_day.setdefault(game_day(g), []).append(g)
    done_days = [d for d, gs in by_day.items() if any(x.get("completed") for x in gs)]
    if not done_days:
        return None
    d = max(done_days)
    gs = by_day[d]
    return {"date": d, "done": sum(1 for x in gs if x.get("completed")), "total": len(gs)}


# ---------------------------------------------------------------- games by day

def load_predictions(key, season):
    out = {}
    pdir = storage.sport_dir(key) / str(season) / "predictions"
    if pdir.exists():
        for p in sorted(pdir.glob("*.csv")):
            for r in read_csv(p):
                out[r["game_id"]] = r
    return out


class RankBook:
    """Hareball ranks as of the morning of a given day (from the daily snapshots)."""

    def __init__(self, key, season, current_rows):
        self.dir = storage.sport_dir(key) / str(season) / "ratings_history"
        self.dates = sorted(p.stem for p in self.dir.glob("*.csv")) if self.dir.exists() else []
        self.current = {r["team_id"]: num(r["rank"], int) for r in current_rows}
        self.cache = {}

    def on(self, day):
        prior = [d for d in self.dates if d < day]
        if not prior:
            return self.current
        d = prior[-1]
        if d not in self.cache:
            self.cache[d] = {r["team_id"]: num(r["rank"], int) for r in read_csv(self.dir / f"{d}.csv")}
        return self.cache[d]


def game_json(g, pred, ranks, season, teams, published):
    st = start_local(g)
    side = {}
    for s in ("away", "home"):
        tid = g.get(f"{s}_id", "")
        cid = g.get(f"{s}_conf_id") or teams.get(tid, {}).get("conf_id", "")
        side[s] = {
            "id": tid, "name": g.get(f"{s}_team", ""), "d1": bool(g.get(f"{s}_d1")),
            "conf": conf_name(cid, season) if g.get(f"{s}_d1") else "Non-D-I",
            "high": cid in HIGH_MAJOR_IDS,
            "rk": ranks.get(tid) if g.get(f"{s}_d1") else None,
            "ap": num(g.get(f"{s}_ap"), int),
            "score": num(g.get(f"{s}_score"), int) if g.get("completed") else None,
        }
    out = {
        "id": g["game_id"], "start": st.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ") if st else None,
        "status": g.get("status", ""), "final": bool(g.get("completed")),
        "neutral": bool(g.get("neutral_site")), "conf_game": bool(g.get("conference_game")),
        "note": g.get("note", ""), "tv": g.get("tv", ""),
        "away": side["away"], "home": side["home"],
    }
    tg = postseason.tag(g, lambda cid: conf_name(cid, season))
    if tg:
        out["tag"] = tg["t"]
    if pred and published:
        out["pred"] = {
            "away": num(pred.get("away_pred")), "home": num(pred.get("home_pred")),
            "home_wp": num(pred.get("home_win_prob")),
            "locked": is_true(pred.get("locked")), "recalc": pred.get("source") == "recalculated",
            "correct": None if pred.get("correct", "") == "" else is_true(pred.get("correct")),
        }
    return out


def build_days(key, season, games, ratings_rows, teams, published, out_dir):
    preds = load_predictions(key, season)
    ranks = RankBook(key, season, ratings_rows)
    by_day = {}
    for g in games.values():
        if g.get("status") in DROP_STATUSES or not g.get("on_schedule", True):
            continue
        if not (g.get("home_d1") or g.get("away_d1")):
            continue
        by_day.setdefault(game_day(g), []).append(g)
    index = []
    for d in sorted(by_day):
        day_ranks = ranks.on(d)
        gl = sorted(by_day[d], key=lambda g: (start_local(g) or datetime.max.replace(tzinfo=LOCAL), g["game_id"]))
        rows = [game_json(g, preds.get(g["game_id"]), day_ranks, season, teams, published) for g in gl]
        write_json(out_dir / "days" / f"{d}.json", {"date": d, "games": rows})
        index.append({"date": d, "games": len(rows), "final": sum(1 for r in rows if r["final"])})
    write_json(out_dir / "days.json", index)
    return index


# ---------------------------------------------------------------- posting page

def posting_json(key, season, games, preds, ratings_rows, teams, conf_ids=(), as_of=None):
    """Data for the Posting page's national posts (the conference posts read conf<id>.json)."""
    sdir = storage.sport_dir(key) / str(season)
    hist = sdir / "ratings_history"
    snap_dates = sorted(p.stem for p in hist.glob("*.csv")) if hist.exists() else []
    snaps = {}

    def snap(d):
        if d not in snaps:
            snaps[d] = read_csv(hist / f"{d}.csv") if d in snap_dates else None
        return snaps[d]

    ranks = RankBook(key, season, ratings_rows)
    current = {r["team_id"]: num(r["rank"], int) for r in ratings_rows}

    # Today's Top Games, as locked each morning by build_ratings.py
    top = {}
    tdir = sdir / "top_games"
    for p in sorted(tdir.glob("*.csv")) if tdir.exists() else []:
        top[p.stem] = [[r["game_id"], num(r["watch_score"]), num(r["away_rank"], int), num(r["home_rank"], int),
                        num(r["away_pred"]), num(r["home_pred"]), num(r["home_win_prob"])] for r in read_csv(p)]

    # Upsets: every finished game with a locked pregame prediction, ranked by the winner's chance
    done = []
    for gid, pr in preds.items():
        g = games.get(gid)
        if not g or not g.get("completed") or pr.get("correct", "") == "" or not is_true(pr.get("locked")):
            continue
        hwp = num(pr.get("home_win_prob"))
        hs, as_ = num(g.get("home_score"), int), num(g.get("away_score"), int)
        if hwp is None or hs is None or as_ is None or hs == as_:
            continue
        home_won = hs > as_
        done.append((game_day(g), hwp if home_won else 1 - hwp, g, home_won))
    upsets = []
    for d, wp, g, home_won in done:
        win, lose = ("home", "away") if home_won else ("away", "home")
        before = ranks.on(d)
        kind = posting.upset_kind(wp, before.get(g[f"{lose}_id"]), num(g.get(f"{lose}_ap"), int))
        if not kind:
            continue
        so_far = [x for x in done if x[0] <= d]
        after_rows = snap(d)
        after = {r["team_id"]: num(r["rank"], int) for r in after_rows} if after_rows else current
        upsets.append({"d": d, "id": g["game_id"], "kind": kind, "wp": round(wp, 3),
                       "place": 1 + sum(1 for x in so_far if x[1] < wp), "total": len(so_far),
                       "after": {g[f"{s}_id"]: after.get(g[f"{s}_id"]) for s in (win, lose)}})
    upsets.sort(key=lambda u: (u["d"], u["wp"]))

    # Sunday Top 25: ratings through Saturday, with the change since the Sunday before
    weekly = {}
    for d in snap_dates:
        day = date.fromisoformat(d)
        if day.weekday() != 5:          # Saturday's end-of-day snapshot = the Sunday ranking
            continue
        rows = sorted(snap(d), key=lambda r: num(r["rank"], int))[:25]
        prev_rows = snap((day - timedelta(days=7)).isoformat())
        prev = {r["team_id"]: num(r["rank"], int) for r in prev_rows} if prev_rows else {}
        weekly[(day + timedelta(days=1)).isoformat()] = [
            [num(r["rank"], int), r["team_id"], r["team"], conf_name(r["conf_id"], season, r.get("conference", "")),
             num(r["d1_w"], int), num(r["d1_l"], int), num(r["adj_em"]), prev.get(r["team_id"])] for r in rows]

    # Conference tournaments (Bracket + Ticket Punched graphics) and the Conferences to watch row:
    # today's flags plus the last flags.DAYS_KEPT days, so unmarked ones can carry forward on the page
    gday = as_of or (datetime.now(LOCAL) - timedelta(hours=GAME_DAY_CUTOFF_HOUR)).date().isoformat()
    since = (date.fromisoformat(gday) - timedelta(days=flags.DAYS_KEPT)).isoformat()
    days = [d for d in flags.log_days(sdir, since) if d <= gday]
    log = read_csv(sdir / "watch_log.csv")
    odds = read_csv(sdir / "title_odds.csv")
    conf_overrides = load_conference_overrides(key)
    carry_from = (date.fromisoformat(gday) - timedelta(days=flags.CARRY_DAYS)).isoformat()
    tourney, watch, title, outlooks = {}, {}, {}, {}

    def ranks_after(d):
        rows = snap(d) if d < gday else None
        return {r["team_id"]: num(r["rank"], int) for r in rows} if rows else current
    for cid in conf_ids:
        ol_path = sdir / f"outlook_conf{cid}.json"
        ol = json.loads(ol_path.read_text(encoding="utf-8")) if ol_path.exists() else None
        if ol:
            outlooks[cid] = ol
        fmt = formats.tournament_format(key, cid, season)
        st_rows = read_csv(sdir / f"standings_conf{cid}.csv")
        names = {r["team_id"]: r["team"] for r in st_rows}
        tp = tourney_post(season, games, preds, teams, cid, st_rows, fmt, current, ol, gday,
                          no_ncaa=formats.ncaa_ineligible(key, season), bid_rule=formats.bid_rule(key, cid)) \
            if fmt and st_rows else None
        if tp:
            tourney[cid] = tp
        # Title clinch banners: a share or the outright regular-season title, for as long as the flag carries forward
        cg = [g for g in games.values() if g.get("status") not in DROP_STATUSES and is_conference_game(g, set(names), conf_overrides)]
        clinches = titles.posts(
            log, odds, cid, set(names),
            cg, games.values(), lambda t: teams.get(t, {}).get("team") or names.get(t, t), ranks_after, gday, carry_from, game_day)
        if clinches:
            title[cid] = [dict(p, k=flags.title_id(cid, p["id"], "title_" + p["kind"])) for p in clinches]
        per_day = {d: flags.day_flags(sdir, d, cid, fmt, names, len(st_rows), log) for d in days if d != gday}
        per_day[gday] = flags.today_flags(sdir, gday, cid, ol, fmt, names)
        ch = (tp or {}).get("champ")
        tk_day = ((tp or {}).get("ticket") or ch or {}).get("day")
        if ch and ch["day"] and ch["day"] >= since:
            # Same id as the Ticket Punched post, so marking either marks both
            per_day.setdefault(ch["day"], {})["champion"] = [{"k": f"p:{cid}:ticket:{tk_day}",
                                                             "t": f"{ch['name']} won the {conf_name(cid, season)} Tournament"}]
        for d, chips in per_day.items():
            if chips:
                watch.setdefault(d, []).append({"id": cid, "name": conf_name(cid, season), "slug": conferences.slug(cid),
                                                "chips": [[k, chips[k]] for k in flags.CHIPS if k in chips]})
    strong = post_schedule.strength_order(ratings_rows, conf_ids)   # the Conferences page order
    schedule = post_schedule.page_data(sdir, key, season, strong, outlooks,
                                       lambda t: teams.get(t, {}).get("team", ""))

    return {"season": season, "day": gday,
            "teams": {t: [v.get("abbreviation") or v.get("team", ""), "#" + (v.get("color") or "5A6170"),
                          "#" + v["alt_color"] if v.get("alt_color") else None]
                      for t, v in teams.items()},
            "top": top, "upsets": upsets, "weekly": weekly, "tourney": tourney, "titles": title,
            "watch": {"days": watch, "strength": strong, "carry": flags.CARRY_DAYS},
            "schedule": schedule,
            "rules": {"upset": posting.UPSET_MAX_CHANCE, "stunner": posting.STUNNER_MAX_CHANCE,
                      "loser_rank": posting.UPSET_LOSER_MAX_RANK}}


def tourney_post(season, games, preds, teams, conf, st_rows, fmt, ranks_now, ol, day, no_ncaa=None,
                 bid_rule="runner_up"):
    """A conference tournament as the Posting page draws it: every bracket game (teams, seeds, score or
    tip-off time, TV and pre-game win chances) and, once the title game is final, the champion's road.
    Returns None until the bracket is set (every seed locked)."""
    seed_of = {r["team_id"]: num(r["position"], int) for r in st_rows}
    team_at = {num(r["position"], int): r["team_id"] for r in st_rows}
    locked = bool(ol) and bool(ol.get("teams")) and all(
        (v.get("possible") or [0, 1])[0] == (v.get("possible") or [0, 1])[1] for v in ol["teams"].values())
    own = [g for g in games.values() if is_own_tourney(g, conf) and g.get("on_schedule", True)
           and g.get("status") not in DROP_STATUSES]
    if not locked and not own:
        return None
    by_pair = {}
    for g in sorted(own, key=lambda g: (g["date_local"], g["game_id"])):
        by_pair[frozenset((g["home_id"], g["away_id"]))] = g
    name = lambda t: teams.get(t, {}).get("team") or next((r["team"] for r in st_rows if r["team_id"] == t), t)
    winners, out = {}, []
    seeds = [team_at.get(i) for i in range(1, max(team_at, default=0) + 1)]
    for gid, rnd, top, bottom in fmt["games"]:
        ids = [formats.slot_team(fmt, x, seeds, winners, seed_of) for x in (top, bottom)]
        g = by_pair.get(frozenset(ids)) if all(ids) else None
        pr = preds.get(g["game_id"]) if g else None
        hwp = num(pr.get("home_win_prob")) if pr else None
        done = bool(g and g.get("completed") and num(g.get("home_score"), int) is not None)
        sides = []
        for t in ids:
            if not t:
                sides.append(None)
                continue
            sd = {"id": t, "seed": seed_of.get(t), "name": name(t)}
            if g:
                h = g["home_id"] == t
                sd["score"] = num(g.get("home_score" if h else "away_score"), int) if done else None
                sd["wp"] = None if hwp is None else round(hwp if h else 1 - hwp, 3)
            sides.append(sd)
        if done:
            hs, as_ = num(g["home_score"], int), num(g["away_score"], int)
            winners[gid] = g["home_id"] if hs > as_ else g["away_id"]
        st = start_local(g) if g else None
        out.append({"id": gid, "r": rnd, "t": sides[0], "b": sides[1], "final": done,
                    "src": [formats.slot_from(x) for x in (top, bottom)],
                    "day": game_day(g) if g else None, "date": g["date_local"] if g else None,
                    "start": st.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ") if st else None,
                    "tv": (g.get("tv") or "") if g else "", "status": g.get("status", "") if g else ""})
    res = {"set": locked, "rounds": fmt["round_names"], "games": out, "champ": None, "ticket": None}
    last = out[-1]
    champ = winners.get(fmt["games"][-1][0])

    def road(t, extra=None):
        """t's games in this tournament (plus an extra NCAA bid game), record and rank, as the Ticket
        Punched graphic draws them."""
        path = []
        for x in out:
            if not x["final"] or t not in ((x["t"] or {}).get("id"), (x["b"] or {}).get("id")):
                continue
            me, opp = (x["t"], x["b"]) if x["t"]["id"] == t else (x["b"], x["t"])
            path.append({"round": fmt["round_names"][x["r"]], "opp": {k: opp[k] for k in ("id", "seed", "name")},
                         "us": me["score"], "them": opp["score"], "wp": me.get("wp")})
        end = last
        if extra:
            g, opp = extra
            h = g["home_id"] == t
            pr = preds.get(g["game_id"])
            hwp = num(pr.get("home_win_prob")) if pr else None
            path.append({"round": "NCAA bid game", "opp": {"id": opp, "seed": seed_of.get(opp), "name": name(opp)},
                         "us": num(g["home_score" if h else "away_score"], int),
                         "them": num(g["away_score" if h else "home_score"], int),
                         "wp": None if hwp is None else round(hwp if h else 1 - hwp, 3)})
            end = {"day": game_day(g), "date": g["date_local"]}
        w = l = 0
        for g in games.values():
            if g.get("completed") and t in (g.get("home_id"), g.get("away_id")) and g["date_local"] <= end["date"]:
                hs, as_ = num(g.get("home_score"), int), num(g.get("away_score"), int)
                if hs is None or as_ is None or hs == as_:
                    continue
                won = (hs > as_) == (g["home_id"] == t)
                w, l = w + won, l + (not won)
        return {"id": t, "name": name(t), "seed": seed_of.get(t), "rec": f"{w}-{l}",
                "rank": ranks_now.get(t), "day": end["day"], "date": end["date"], "path": path}

    if champ and last["final"]:
        res["champ"] = road(champ)
        # The NCAA bid (and the Ticket Punched post): the champion, unless it can't go to the NCAA
        # Tournament (Division I transition); then formats.BID_RULES says who does
        no_ncaa = no_ncaa or set()
        if champ not in no_ncaa:
            res["ticket"] = dict(res["champ"], how="champion")
        else:
            runner = last["b"]["id"] if last["t"]["id"] == champ else last["t"]["id"]
            if runner not in no_ncaa:
                res["ticket"] = dict(road(runner), how="runner_up", champ_name=name(champ))
            elif bid_rule == "nec":
                # Both finalists can't go: the two semifinal losers play one more game for the bid
                semis = [x for x in out if x["id"] in [formats.slot_from(s) for s in fmt["games"][-1][2:]]]
                losers = [(x["b"] if winners.get(x["id"]) == x["t"]["id"] else x["t"])["id"]
                          for x in semis if x["final"] and x["id"] in winners]
                if len(losers) == 2:
                    extra = [g for g in games.values() if {g.get("home_id"), g.get("away_id")} == set(losers)
                             and g["date_local"] >= last["date"] and g.get("completed")
                             and num(g.get("home_score"), int) is not None]
                    if extra:
                        g = max(extra, key=lambda g: g["date_local"])
                        hs, as_ = num(g["home_score"], int), num(g["away_score"], int)
                        won = g["home_id"] if hs > as_ else g["away_id"]
                        other = losers[0] if won == losers[1] else losers[1]
                        res["ticket"] = dict(road(won, (g, other)), how="extra_game", champ_name=name(champ))
    return res


# ---------------------------------------------------------------- conference page

def conference_json(key, sport, season, games, teams, conf, as_of=None):
    """Standings, bracket, outlook and scenario data for one conference's page.
    With as_of, the season is shown as it stood at the end of that day (the late-season preview)."""
    sdir = storage.sport_dir(key) / str(season)
    overrides = load_conference_overrides(key)
    seasons_label_cache[season] = seasons.label(sport, season)
    inputs = simulate.conference_inputs(key, sport, season, games, conf, net_ranks=load_net_ranks(key, season),
                                        overrides=overrides, as_of=as_of)
    base = inputs["base"]
    fmt = formats.tournament_format(key, conf, season)
    if as_of:
        rows = base.table()
        for r in rows:
            r["seed_note"] = formats.seed_note(fmt, r["position"]) if fmt else ""
    else:
        rows = read_csv(sdir / f"standings_conf{conf}.csv")
    if not rows:
        return None
    members = {r["team_id"] for r in rows}
    played, left = len(inputs["played"]), len(inputs["remaining"])
    last_played = max((g["date"] for g in inputs["played"]), default="")
    standings = [{
        "pos": num(r["position"], int), "id": r["team_id"], "team": r["team"],
        "cw": num(r["conf_w"], int), "cl": num(r["conf_l"], int), "gb": r["games_back"],
        "overall": r["overall"], "seed_note": r["seed_note"],
        "note": r["tiebreaker"] if any(k in (r.get("tiebreaker") or "") for k in ("Tied", "Not eligible")) else "",
        "unresolved": is_true(r.get("unresolved")),
        "inel": is_true(r.get("ineligible")), "place": num(r.get("place"), int),
    } for r in rows]
    bracket = []
    if fmt:
        seeds = {s["pos"]: s["team"] for s in standings}
        def slot(x):
            if x[0] == "seed":
                return {"seed": x[1], "team": seeds.get(x[1], "")}
            if x[0] == "pick":   # reseeded: the k-th best seed among a pool; "via" only places the line
                return {"pool": x[1], "pick": x[2], "via": x[3], "label": formats.pick_label(fmt, x)}
            return {"from": x[1]}
        for gid, rnd, top, bottom in fmt["games"]:
            bracket.append({"id": gid, "round": rnd, "top": slot(top), "bottom": slot(bottom)})
    hist = {}
    for r in read_csv(sdir / f"standings_history_conf{conf}.csv"):
        if as_of and r["date"] > as_of:
            continue
        hist.setdefault(r["date"], {})[r["team_id"]] = num(r["position"], int)
    out = {
        "history": {"dates": sorted(hist), "pos": {t: [hist[d].get(t) for d in sorted(hist)] for t in members}},
        "season": season, "label": seasons.label(sport, season), "conf_id": conf, "name": conf_name(conf, season),
        "full_name": conferences.full_name(conf, season), "slug": conferences.slug(conf),
        "official_tiebreakers": conferences.official_tiebreakers(key, conf),
        "tiebreak_summary": formats.tiebreak_summary(key, conf),
        "provisional_note": formats.provisional_note(key, conf),
        "last_resort": formats.last_resort(key, conf),
        "played": played, "left": left, "through": as_of or last_played, "preview": bool(as_of),
        "standings": standings, "rounds": fmt["round_names"] if fmt else [], "bracket": bracket,
        "pools": {k: [slot(x) for x in v] for k, v in fmt.get("pools", {}).items()} if fmt else {},
        "tourney": inputs["tourney_games"],
        "colors": {t: "#" + (teams.get(t, {}).get("color") or "5A6170") for t in members},
        "short": {t: teams.get(t, {}).get("abbreviation") or "" for t in members},
        # Can't go to the NCAA Tournament (Division I transition), and who takes the bid if one wins
        "no_ncaa": sorted(members & formats.ncaa_ineligible(key, season)), "bid_rule": formats.bid_rule(key, conf),
    }

    # Outlook (finish grid, tournament odds, clinch marks, paths, scenarios), from the hourly data job
    outlook_path = sdir / (f"outlook_preview_conf{conf}.json" if as_of else f"outlook_conf{conf}.json")
    if outlook_path.exists():
        ol = json.loads(outlook_path.read_text(encoding="utf-8"))
        if "exact" in ol and (not as_of or ol.get("as_of") == as_of):
            out["outlook"] = {k: ol.get(k) for k in ("exact", "outcomes", "sims", "games_left", "teams", "milestones",
                                                     "paths", "scenarios", "remaining")}

    # Scenario sandbox: played-game counts for the standings engine, plus every conference game
    out["scenario"] = {
        "state": simulate.engine_state(base),
        "played": [{"id": g["game_id"], "d": g["date"], "h": g["home"], "a": g["away"], "n": g["neutral"],
                    "hs": g["hs"], "as": g["as"]} for g in inputs["played"]],
        "left": [{"id": g["game_id"], "d": g["date"], "h": g["home"], "a": g["away"], "n": g["neutral"],
                  "p": g["p_home"]} for g in inputs["remaining"]],
    }
    return out


def hub_entry(cj, rk, season_confs, games, final):
    """One card on the Conferences page, plus the team ratings behind its boxplot."""
    cid = cj["conf_id"]
    members = [t for t in rk["teams"] if season_confs.get(t["id"]) == cid and t["em"] is not None]
    st = cj["standings"]
    e = {"id": cid, "name": cj["name"], "full_name": cj["full_name"], "slug": cj["slug"],
         "high": cid in HIGH_MAJOR_IDS, "teams": len(st), "played": cj["played"], "total": cj["played"] + cj["left"],
         "bracket": bool(cj["rounds"]), "official": bool(cj["official_tiebreakers"]),
         "held": bool(cj.get("provisional_note")),
         "em": sorted(([t["id"], t["team"], t["em"], t["rk"]] for t in members), key=lambda x: -x[2])}
    if members:
        b = max(members, key=lambda t: t["em"])
        e["best"] = {"id": b["id"], "team": b["team"], "rk": b["rk"], "em": b["em"]}
    if st and cj["played"]:
        lead = min(st, key=lambda r: r.get("place") or r["pos"])   # by record, ineligible teams included
        top = [r for r in st if (r["cw"], r["cl"]) == (lead["cw"], lead["cl"])]
        e["leader"] = {"id": lead["id"], "team": lead["team"], "rec": f"{lead['cw']}-{lead['cl']}", "tied": len(top) - 1}
    ol = cj.get("outlook")
    if ol and cj["left"]:
        tt = ol["teams"]
        t = max(tt, key=lambda x: tt[x]["title"][0])
        e["title_fav"] = {"id": t, "team": cj["scenario"]["state"]["names"].get(t, ""), "pct": tt[t]["title"][0]}
        if cj["rounds"]:
            t = max(tt, key=lambda x: tt[x]["rounds"][-1])
            e["tourney_fav"] = {"id": t, "team": cj["scenario"]["state"]["names"].get(t, ""), "pct": tt[t]["rounds"][-1]}
    champ = next((tid for tid, r in postseason.conference_tourney_results(
        [g for g in games.values() if g.get("home_conf_id") == cid]).items() if r["champion"]), None)
    if champ:
        e["tourney_champ"] = {"id": champ, "team": next((r["team"] for r in st if r["id"] == champ), "")}
    return e


# ---------------------------------------------------------------- postseason page

def load_overrides(key):
    """{field: value} for rows of the Overrides tab that aren't about one game (e.g. final_four)."""
    out = {}
    for r in read_csv(storage.INPUTS_DIR / "overrides.csv"):
        if (r.get("sport") or key).strip().lower() == key and not (r.get("game_id") or "").strip() and r.get("field"):
            out[r["field"].strip().lower()] = (r.get("value") or "").strip()
    return out


def postseason_json(key, sport, season, games, teams, final, as_of=None, ratings_rows=None):
    """Every postseason tournament ESPN lists for the season, or None before Selection Sunday."""
    sdir = storage.sport_dir(key) / str(season)
    rat = ratings_rows if ratings_rows is not None else read_csv(sdir / "ratings.csv")
    meta_path = sdir / "ratings_meta.json"
    if not rat or not meta_path.exists():
        return None
    model = Model(rat, json.loads(meta_path.read_text()))
    names = {}
    for g in games.values():
        for s in ("home", "away"):
            names[g[f"{s}_id"]] = g[f"{s}_team"]
    ctx = postseason.Ctx(model, names, as_of)
    rows = list(games.values()) if not as_of else postseason.as_it_stood(games.values(), as_of)
    overrides = load_overrides(key)
    saved = sdir / "ncaa_bracket.json"
    if saved.exists():
        found = json.loads(saved.read_text())
        overrides["_quarters"], overrides["_semis"] = found.get("quarters"), found.get("semis")
    for tkey in ("nit", "crown", "cbi"):  # brackets typed in the Overrides tab, saved by save_brackets.py
        typed = sdir / f"bracket_{tkey}.json"
        if typed.exists():
            overrides["_bracket_" + tkey] = json.loads(typed.read_text()).get("slots")
    tours = postseason.build(ctx, rows, overrides)
    if not tours:
        return None
    ids = set()
    for t in tours:
        for v in t["views"].values():
            for col in v:
                for gm in col["games"]:
                    for sl in gm["slots"]:
                        ids.update([sl["id"]] if "id" in sl else sl.get("ids", []))
                    ids.update(gm.get("likely", []))
                    if gm.get("feeds", {}).get("opp"):
                        ids.add(gm["feeds"]["opp"])
    rank = {r["team_id"]: num(r["rank"], int) for r in rat}
    return {"season": season, "label": seasons.label(sport, season), "final": final, "as_of": as_of,
            "tournaments": tours,
            "teams": {t: {"name": names.get(t) or teams.get(t, {}).get("team", ""), "rk": rank.get(t)} for t in ids if t}}


def team_postseason(pj, games=None, sport=None, season=None, final=False):
    """{team_id: [what the team page shows for each tournament the team is in]}:
    the conference tournament first, then any postseason tournament."""
    out = {}
    if games:
        seeds = {}
        for tid, e in postseason.conference_tourney_results(list(games.values())).items():
            entry = {"key": "conf", "name": e["name"], "alive": e["alive"], "champion": e["champion"],
                     "lost_in": e.get("lost_in")}
            cid = e["conf_id"]
            if formats.tournament_format(sport["key"], cid, season):   # bracket added: seed + link to it
                if cid not in seeds:
                    seeds[cid] = {r["team_id"]: num(r["position"], int) for r in read_csv(
                        storage.sport_dir(sport["key"]) / str(season) / f"standings_conf{cid}.csv")}
                entry["seed"] = seeds[cid].get(tid)
                entry["link"] = (f"conference.html?c={conferences.slug(cid)}&" + (f"season={season}&" if final else "")
                                 + "tab=bracket")
            out.setdefault(tid, []).append(entry)
    if not pj:
        return out
    lost_in = {}
    for g in sorted(games.values() if games else [], key=postseason.sort_key):
        t = postseason.tournament_of(g)
        if t and g.get("completed") and len(postseason.ids_of(g)) == 2:
            loser = [x for x in postseason.ids_of(g) if x != postseason.winner(g)][0]
            lost_in[(t["key"], loser)] = postseason.round_label(g["note"])
    for t in pj["tournaments"]:
        if t["kind"] == "ncaa":
            alive = {o["id"]: o for o in t["odds"]}
            for tid in t["seeds"]:
                e = {"key": t["key"], "name": t["name"], "seed": t["seeds"][tid], "region": t["team_region"].get(tid),
                     "alive": tid in alive, "champion": t["champion"] == tid, "lost_in": lost_in.get((t["key"], tid))}
                if tid in alive and not t["champion"]:
                    e["reach"] = [[c, alive[tid]["r"][i]] for i, c in enumerate(t["cols"]) if t["show"][i]]
                out.setdefault(tid, []).append(e)
        else:
            alive = {o["id"]: o for o in t["odds"]}
            field = set()
            for col in t["views"]["Bracket"]:
                for gm in col["games"]:
                    for sl in gm["slots"]:
                        field.update([sl["id"]] if "id" in sl else sl.get("ids", []))
            for tid in field:
                e = {"key": t["key"], "name": t["name"], "alive": tid in alive, "champion": t["champion"] == tid,
                     "lost_in": lost_in.get((t["key"], tid))}
                if tid in alive and not t["champion"]:
                    o = alive[tid]
                    if t.get("cols"):  # bracket known: chance to reach each round
                        e["reach"] = [[c, o["r"][i]] for i, c in enumerate(t["cols"]) if t["show"][i]]
                    else:
                        e["reach"] = ([["Next game", o["next"]]] if o["next"] is not None else []) + \
                            ([["Champion", o["title"]]] if o["title"] is not None else [])
                out.setdefault(tid, []).append(e)
    return out


def rankings_post(tp, season):
    """{team_id: [tag]} for the Rankings page: one tag per postseason tournament (not conference
    tournaments). Each tag: short name, champion / out flags, hover text and its bracket link."""
    short = {t["key"]: t["short"] for t in postseason.TOURNAMENTS}
    nice = {"1st Round": "First round", "2nd Round": "Second round", "3rd Round": "Third round"}
    out = {}
    for tid, entries in tp.items():
        for e in entries:
            if e["key"] == "conf":
                continue
            bits = [e["name"]]
            if e.get("seed"):
                bits.append(f"{e['seed']} seed" + (f", {e['region']}" if e.get("region") else ""))
            bits.append("Champion" if e["champion"] else
                        f"Lost in {nice.get(e['lost_in'], e['lost_in'])}" if e.get("lost_in") else
                        "Still alive" if e["alive"] else "Out")
            out.setdefault(tid, []).append({
                "k": e["key"], "s": short[e["key"]], "ch": bool(e["champion"]),
                "out": not e["alive"] and not e["champion"], "d": " · ".join(bits),
                "url": f"postseason.html?season={season}&t={e['key']}"})
    return out


# ---------------------------------------------------------------- main

def main():
    now = datetime.now(LOCAL)
    today = now.date()
    if SITE_DATA.exists():
        shutil.rmtree(SITE_DATA)
    meta = {"updated": now.strftime("%Y-%m-%dT%H:%M:%S%z"), "sports": {}}
    for key, sport in config.SPORTS.items():
        if not sport.get("enabled"):
            continue
        teams = storage.load_teams(key)
        cur = seasons.current_season(sport, today)
        season_dirs = sorted((int(p.name) for p in storage.sport_dir(key).iterdir()
                              if p.is_dir() and p.name.isdigit()), reverse=True)
        season_list = []
        for season in season_dirs:
            sdir = storage.sport_dir(key) / str(season)
            if not (sdir / "ratings.csv").exists():
                continue
            _, end = seasons.window(sport, season)
            final = today > end
            if season > cur:
                continue
            out_dir = SITE_DATA / key / str(season)
            games = storage.load_games(key, season)
            rk = rankings_json(key, season, final, games)
            entry = {"season": season, "label": seasons.label(sport, season), "final": final,
                     "published": rk["published"], "publish_date": rk["publish_date"],
                     "teams": len(rk["teams"])}
            write_json(out_dir / "rankings.json", rk)
            preds = load_predictions(key, season)
            meta_path = sdir / "ratings_meta.json"
            season_confs = season_conferences(games)
            conf_ids = conferences.in_season(games.values())
            outlooks = {}
            if not final:
                for cid in conf_ids:
                    op = sdir / f"outlook_conf{cid}.json"
                    if op.exists():
                        outlooks[cid] = json.loads(op.read_text())
            pj = postseason_json(key, sport, season, games, teams, final)
            if pj:
                write_json(out_dir / "postseason.json", pj)
                entry["postseason"] = [t["key"] for t in pj["tournaments"]]
            tp = team_postseason(pj, games, dict(sport, key=key), season, final)
            post_tags = rankings_post(tp, season)
            if post_tags:  # tags on the Rankings page (kept for good on past seasons)
                write_json(out_dir / "rankings.json", dict(rk, post=post_tags))
            ctx = {"key": key, "season": season, "games": games, "preds": preds, "rankings": rk,
                   "postseason": tp, "conf_label": lambda cid, s=season: conf_name(cid, s),
                   "drop_statuses": DROP_STATUSES, "season_confs": season_confs,
                   "ratings_meta": json.loads(meta_path.read_text()) if meta_path.exists() else {},
                   "outlooks": outlooks, "teams": teams}
            entry["team_pages"] = site_teams.build_teams(ctx, out_dir)
            if rk["published"]:
                write_json(out_dir / "track.json", site_teams.track_record(preds, rk["publish_date"]))
                entry["track"] = True
            if not final:
                entry["through"] = through_line(games)
                days = build_days(key, season, games, read_csv(sdir / "ratings.csv"), teams,
                                  rk["published"], out_dir)
                entry["days"] = len(days)
                write_json(out_dir / "posting.json",
                           posting_json(key, season, games, preds, read_csv(sdir / "ratings.csv"), teams, conf_ids))
            # Conference pages: live for the current season; final standings, chart and bracket for past ones
            hub, entry["conferences"] = [], []
            for cid in conf_ids:
                cj = conference_json(key, sport, season, games, teams, cid)
                if not cj:
                    continue
                if final:
                    cj.pop("scenario", None)   # every game is played: nothing left to pick
                    cj.pop("outlook", None)
                    cj["final"] = True
                write_json(out_dir / f"conf{cid}.json", cj)
                # "done" = official tiebreakers and the tournament bracket are both added (otherwise "Coming soon").
                # A conference in formats.PROVISIONAL_RULES stays "Coming soon" until its rules are confirmed.
                entry["conferences"].append({"id": cid, "name": cj["name"], "slug": cj["slug"],
                                             "done": bool(cj["official_tiebreakers"] and cj["rounds"]
                                                          and not cj["provisional_note"]),
                                             "held": bool(cj["provisional_note"])})
                hub.append(hub_entry(cj, rk, season_confs, games, final))
            if hub:
                write_json(out_dir / "conferences.json", {"season": season, "final": final, "conferences": hub})
            pprev = sport.get("postseason_preview")
            if pprev and pprev["season"] == season:
                hist = sdir / "ratings_history"
                day_after = (date.fromisoformat(pprev["as_of"]) + timedelta(days=1)).isoformat()
                snap = next((hist / f"{d}.csv" for d in (day_after, pprev["as_of"]) if (hist / f"{d}.csv").exists()), None)
                pv = postseason_json(key, sport, season, games, teams, False, as_of=pprev["as_of"],
                                     ratings_rows=read_csv(snap) if snap else None)
                if pv:
                    write_json(out_dir / "postseason_preview.json", pv)
                    entry["postseason_preview"] = pprev["as_of"]
            prev = sport.get("outlook_preview")
            if prev and prev["season"] == season:
                for cid in prev.get("conferences", []):
                    pj = conference_json(key, sport, season, games, teams, cid, as_of=prev["as_of"])
                    if pj and pj.get("outlook"):
                        write_json(out_dir / f"conf{cid}_preview.json", pj)
                        entry["preview"] = prev["as_of"]
                        entry.setdefault("preview_conferences", []).append(conferences.slug(cid))
            season_list.append(entry)
        # Default view: the current season once its ratings are public, otherwise the latest final one
        default = next((s["season"] for s in season_list if s["published"]), None)
        if default is None and season_list:
            default = season_list[0]["season"]
        meta["sports"][key] = {"name": sport["name"], "current": cur, "default": default,
                               "seasons": season_list, "today": today.isoformat(),
                               "high_major_ids": sorted(HIGH_MAJOR_IDS, key=int),
                               "high_major": sorted(conf_name(c, cur) for c in HIGH_MAJOR_IDS)}
        print(f"[{sport['label']}] site data: {', '.join(s['label'] for s in season_list)}")
    # Which saved data this is, so the data job can tell when a publish failed
    try:
        meta["version"] = subprocess.run(["git", "rev-parse", "HEAD"], cwd=SITE_DATA.parent, capture_output=True,
                                         text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        pass
    write_json(SITE_DATA / "meta.json", meta)


if __name__ == "__main__":
    main()
