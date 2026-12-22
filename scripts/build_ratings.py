"""Step 4 of each run: ratings, daily snapshots and game predictions.

For each kept season this writes (under data/<sport>/<season>/):
  ratings.csv                    latest ratings for every Division I team
  ratings_meta.json              settings used, publish date, whether ratings are public yet
  ratings_history/<date>.csv     the ratings as of the end of each day
  predictions/<date>.csv         every Division I game on that date with its prediction and result
  top_games/<date>.csv           Today's Top Games for the Posting page, locked at the first run after 5 AM

Snapshots and predictions are saved, not recalculated later:
  - A day's ratings snapshot keeps updating until 5 AM the next morning (to catch late West Coast
    games), then it is frozen.
  - A game's prediction keeps updating until tip-off, then it is locked and never changes again.
    Only the final score is added afterwards.
  - Days or games from before this system existed are filled in once and marked "recalculated",
    so they're never confused with predictions that were really made beforehand.
"""

import csv
import io
import json
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
from scipy.stats import norm

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hareball import config, posting, publish, seasons, storage  # noqa: E402
from hareball.model import build_game_table, fit, frames, is_connected, settings_from_config  # noqa: E402

LOCAL = ZoneInfo(config.TIMEZONE)

RATING_FIELDS = ["rank", "team_id", "team", "conf_id", "conference", "conf_rank", "adj_em", "adj_o",
                 "adj_d", "adj_t", "d1_games", "d1_w", "d1_l", "provisional"]
SNAPSHOT_FIELDS = ["date", "source"] + RATING_FIELDS
PRED_FIELDS = ["date", "time_local", "game_id", "away_team", "home_team", "neutral_site",
               "away_pred", "home_pred", "home_margin", "home_win_prob", "favorite", "fav_win_prob",
               "made_at", "locked", "source", "status", "away_score", "home_score", "correct",
               "margin_error", "away_id", "home_id"]


# ---------------------------------------------------------------- small helpers

def read_csv(path):
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_if_changed(path, fields, rows):
    """Write a CSV only if its contents changed (keeps the repository history small)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow({k: r.get(k, "") for k in fields})
    text = buf.getvalue()
    if path.exists() and path.read_text(encoding="utf-8") == text:
        return False
    path.write_text(text, encoding="utf-8")
    return True


def start_time(g):
    try:
        return datetime.strptime(f"{g['date_local']} {g['time_local']}", "%Y-%m-%d %I:%M %p").replace(tzinfo=LOCAL)
    except (ValueError, KeyError):
        return datetime.fromisoformat(g["date_local"]).replace(tzinfo=LOCAL)


def is_true(v):
    return v is True or str(v).lower() in ("true", "1")


# ---------------------------------------------------------------- ratings table

def ratings_rows(f, played, teams, rcfg):
    """Ratings for every team in the fit, ranked, with games played and provisional flag."""
    adj = f.adj()
    games = pd.concat([played.home_id, played.away_id]).value_counts()
    home_win = played.pts_a > played.pts_b
    wins = pd.concat([played.home_id[home_win], played.away_id[~home_win]]).value_counts()
    adj["d1_games"] = adj.team_id.map(games).fillna(0).astype(int)
    adj["d1_w"] = adj.team_id.map(wins).fillna(0).astype(int)
    adj["d1_l"] = adj.d1_games - adj.d1_w
    # Round once, here, and derive AdjEM from the rounded parts so every display adds up
    # (AdjO - AdjD = AdjEM exactly). Rank by the displayed AdjEM; the unrounded value only breaks ties.
    adj["em_raw"] = adj.adj_em
    adj["adj_o"] = adj.adj_o.round(1)
    adj["adj_d"] = adj.adj_d.round(1)
    adj["adj_em"] = (adj.adj_o - adj.adj_d).round(1)
    adj["adj_t"] = adj.adj_t.round(1)
    adj = adj.sort_values(["adj_em", "em_raw"], ascending=False).reset_index(drop=True)
    adj["rank"] = np.arange(1, len(adj) + 1)
    adj["team"] = adj.team_id.map(lambda t: teams.get(t, {}).get("team", t))
    adj["conf_id"] = adj.team_id.map(lambda t: teams.get(t, {}).get("conf_id", ""))
    adj["conference"] = adj.team_id.map(lambda t: teams.get(t, {}).get("conference", ""))
    adj["conf_rank"] = adj.groupby("conf_id").cumcount() + 1
    adj["provisional"] = adj.d1_games < rcfg["provisional_games"]
    return adj[RATING_FIELDS].to_dict("records")


# ---------------------------------------------------------------- one season

def build_season(key, sport, season, now, teams):
    rcfg = sport["ratings"]
    s = settings_from_config(rcfg)
    sdir = storage.sport_dir(key) / str(season)
    games_rows = list(storage.load_games(key, season).values())
    g, b = frames(games_rows, storage.load_box(key, season))
    if g.empty or b.empty:
        return None
    T = build_game_table(g, b)
    if T.empty:
        return None
    start, end = seasons.window(sport, season)
    today = now.date()
    last_day = min(today, end)
    cutoff_hour = config.DAILY_REFRESH_HOUR
    fits = {}

    def fit_through(d):
        """Ratings as of the end of day d (all games on or before d)."""
        if d not in fits:
            played = T[T.date <= d]
            ok = len(played) and is_connected(played)
            fits[d] = (fit(played, d + timedelta(days=1), s), played) if ok else (None, played)
        return fits[d]

    def is_open(d):
        """A day's snapshot keeps updating until the refresh hour the next morning."""
        return now < datetime.combine(d + timedelta(days=1), datetime.min.time(), LOCAL).replace(hour=cutoff_hour)

    # ---- daily snapshots
    hist_dir = sdir / "ratings_history"
    first_day = T.date.min()
    new_snapshots = 0
    d = first_day
    while d <= last_day:
        path = hist_dir / f"{d.isoformat()}.csv"
        if is_open(d) or not path.exists():
            f, played = fit_through(d)
            if f is not None:
                source = "live" if is_open(d) else "recalculated"
                rows = [{"date": d.isoformat(), "source": source, **r} for r in ratings_rows(f, played, teams, rcfg)]
                new_snapshots += write_if_changed(path, SNAPSHOT_FIELDS, rows)
        d += timedelta(days=1)

    # ---- latest ratings
    f_now, played_now = fit_through(last_day)
    if f_now is None:
        print(f"[{sport['label']}] {seasons.label(sport, season)}: too early for ratings (schedule not connected yet)")
        return None
    latest = ratings_rows(f_now, played_now, teams, rcfg)
    write_if_changed(sdir / "ratings.csv", RATING_FIELDS, latest)
    pub_date = publish.publish_date(sport, season)
    meta = {
        "season": seasons.label(sport, season),
        "updated": now.strftime("%Y-%m-%d %I:%M %p %Z"),
        "publish_date": pub_date.isoformat(),
        "published": today >= pub_date,
        "home_court_points": round(float(2 * f_now.h * f_now.tau / 100), 2) if rcfg["model"] == "additive" else None,
        "settings": rcfg,
    }
    (sdir / "ratings_meta.json").write_text(json.dumps(meta, indent=1, default=str), encoding="utf-8")

    # ---- predictions, one file per date
    sigma = rcfg["sigma"]
    pred_dir = sdir / "predictions"
    ahead = rcfg.get("prediction_days_ahead")
    horizon = end if ahead is None else min(end, today + timedelta(days=ahead))
    by_date = {}
    for row in games_rows:
        if row["home_d1"] and row["away_d1"] and row.get("date_local"):
            by_date.setdefault(row["date_local"], []).append(row)

    def sides_swapped(row, game):
        """ESPN sometimes swaps which team is listed home on a neutral court after we've locked a
        prediction. Spot it by team id, or (for rows saved before this check) by the favorite's name
        not matching the side the numbers favor."""
        if str(row.get("home_id", "")) and str(row.get("away_id", "")):
            if str(row["home_id"]) == str(game["away_id"]) and str(row["away_id"]) == str(game["home_id"]):
                return True
            if str(row["home_id"]) == str(game["home_id"]):
                if row.get("home_team") == game["home_team"]:
                    p = float(row.get("home_win_prob") or 0.5)
                    fav = row.get("favorite")
                    return p != 0.5 and ((fav == game["home_team"]) != (p > 0.5))
        return False

    def flip_sides(row):
        r = dict(row)
        r["home_pred"], r["away_pred"] = row.get("away_pred"), row.get("home_pred")
        r["home_margin"] = round(-float(row["home_margin"]), 1)
        r["home_win_prob"] = round(1 - float(row["home_win_prob"]), 3)
        return r

    def predict(fobj, game):
        if fobj is None:
            return None
        site = 0 if game["neutral_site"] else 1
        pa, pb = fobj.predict([game["home_id"]], [game["away_id"]], [site])
        if np.isnan(pa[0]) or np.isnan(pb[0]):
            return None
        margin = float(pa[0] - pb[0])
        p_home = float(norm.cdf(margin / sigma))
        fav_home = margin >= 0
        return {"home_pred": round(float(pa[0]), 1), "away_pred": round(float(pb[0]), 1),
                "home_margin": round(margin, 1), "home_win_prob": round(p_home, 3),
                "favorite": game["home_team"] if fav_home else game["away_team"],
                "fav_win_prob": round(p_home if fav_home else 1 - p_home, 3)}

    record = {"live": [0, 0, 0.0], "recalculated": [0, 0, 0.0]}  # games, correct, total abs error
    changed_files = 0
    for ds in sorted(by_date):
        d = date.fromisoformat(ds)
        if d < first_day or d > horizon:
            continue
        path = pred_dir / f"{ds}.csv"
        existing = {r["game_id"]: r for r in read_csv(path)}
        out = []
        for game in sorted(by_date[ds], key=lambda r: (r["time_local"], r["game_id"])):
            if not game.get("on_schedule", True) and not game["completed"]:
                continue
            gid = game["game_id"]
            old = existing.get(gid)
            started = game["completed"] or now >= start_time(game)
            if old and is_true(old.get("locked")):
                row = dict(old)                          # locked: never change the prediction
                if sides_swapped(row, game):
                    row = flip_sides(row)                # ...but keep it with the right teams
            elif old and started:
                row = dict(old, locked=True)             # tip-off passed: lock the last prediction
                if sides_swapped(row, game):
                    row = flip_sides(row)
            elif started:
                pre, _ = fit_through(d - timedelta(days=1))  # never predicted live: fill in once
                p = predict(pre, game)
                if not p:
                    continue
                row = {**p, "made_at": "", "locked": True, "source": "recalculated"}
            else:
                p = predict(f_now, game)                 # upcoming: refresh with the latest ratings
                if not p:
                    continue
                if old and all(str(old.get(k)) == str(v) for k, v in p.items()):
                    row = dict(old)
                else:
                    row = {**p, "made_at": now.strftime("%Y-%m-%d %I:%M %p"), "locked": False, "source": "live"}
            row.update({"date": ds, "time_local": game["time_local"], "game_id": gid,
                        "away_team": game["away_team"], "home_team": game["home_team"],
                        "neutral_site": game["neutral_site"], "status": game["status"],
                        "away_id": game["away_id"], "home_id": game["home_id"]})
            if game["completed"] and str(game["home_score"]) != "":
                hs, as_ = int(game["home_score"]), int(game["away_score"])
                margin = float(row["home_margin"])
                row.update({"home_score": hs, "away_score": as_,
                            "correct": (margin >= 0) == (hs > as_),
                            "margin_error": round((hs - as_) - margin, 1)})
                src = row.get("source", "live")
                if is_true(row.get("locked")) and src in record and d >= pub_date:
                    record[src][0] += 1
                    record[src][1] += 1 if row["correct"] else 0
                    record[src][2] += abs(row["margin_error"])
            out.append(row)
        if out:
            changed_files += write_if_changed(path, PRED_FIELDS, out)

    # ---- Today's Top Games for the Posting page: picked once each morning, then never changed
    if start <= today <= end:
        posting.lock_top_games(sdir, {r["game_id"]: r for r in games_rows}, now, LOCAL)

    summary = {"season": seasons.label(sport, season), "published": meta["published"],
               "publish_date": meta["publish_date"], "snapshots_written": new_snapshots,
               "prediction_files_changed": changed_files}
    for src, (n, c, err) in record.items():
        summary[f"{src}_games"] = n
        summary[f"{src}_winner_pct"] = round(100 * c / n, 1) if n else None
        summary[f"{src}_avg_miss"] = round(err / n, 1) if n else None
    return summary


def main():
    now = datetime.now(LOCAL)
    out = {}
    for key, sport in config.SPORTS.items():
        if not sport.get("enabled") or not sport.get("ratings"):
            continue
        teams = storage.load_teams(key)
        for season in seasons.kept_seasons(sport, now.date()):
            res = build_season(key, sport, season, now, teams)
            if res:
                out[f"{key}|{season}"] = {"sport": key, **res}
                print(f"[{sport['label']}] {res['season']}: {res}")
    storage.RUN_DIR.mkdir(exist_ok=True)
    (storage.RUN_DIR / "ratings_summary.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
