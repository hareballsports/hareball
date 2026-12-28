"""Inputs for the conference outlook: played games, remaining games and their win chances.

How the outlook uses them (the counting itself lives in outlook.py):
  - Played conference games count as they happened.
  - Each remaining conference game is decided by a random draw using the model's win chance
    (the same chance shown on the Games page).
  - The final standings are worked out with the official tiebreakers (see standings.py);
    a tie that only the NCAA NET can break is ordered by Hareball rating.
  - The conference tournament is then played out on neutral courts with the same model.
    Tournament games that have already been played keep their real result.
"""

import csv
import json
import math
from pathlib import Path

from . import formats, storage
from .standings import ConferenceStandings, is_conference_game, is_own_tourney

DROP_STATUSES = {"Postponed", "Canceled", "Cancelled", "Removed"}


def _read_csv(path):
    path = Path(path)
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def win_prob(margin, sigma):
    """Chance the team with this predicted margin wins: normal CDF(margin / sigma)."""
    return 0.5 * (1 + math.erf(margin / sigma / math.sqrt(2)))


class Model:
    """Win chances from the current Hareball ratings (used where no saved prediction exists)."""

    def __init__(self, ratings_rows, meta):
        self.em = {r["team_id"]: float(r["adj_em"]) for r in ratings_rows if r.get("adj_em")}
        self.tempo = {r["team_id"]: float(r["adj_t"]) for r in ratings_rows if r.get("adj_t")}
        self.avg_tempo = (sum(self.tempo.values()) / len(self.tempo)) if self.tempo else 68.0
        settings = meta.get("settings", {})
        self.sigma = float(settings.get("sigma") or 11.5)
        self.home_court = float(meta.get("home_court_points") or 0.0)

    def margin(self, a, b, a_home=0):
        """Predicted points A wins by. a_home: 1 at home, 0 neutral, -1 away."""
        if a not in self.em or b not in self.em:
            return 0.0
        poss = self.tempo.get(a, self.avg_tempo) + self.tempo.get(b, self.avg_tempo) - self.avg_tempo
        return (self.em[a] - self.em[b]) * poss / 100 + self.home_court * a_home

    def p(self, a, b, a_home=0):
        return win_prob(self.margin(a, b, a_home), self.sigma)


def conference_inputs(key, sport, season, games, conf, net_ranks=None, overrides=None, as_of=None):
    """Everything the simulation and the scenario sandbox need for one season.

    Returns a dict with: base (ConferenceStandings of played games), remaining (list of
    {game_id, date, home, away, neutral, p_home}), played (list of conference games played),
    model (Model), fmt (tournament format or None), tourney_results ({frozenset: winner_id}),
    tourney_games (conference tournament games played, with scores)."""
    sdir = storage.sport_dir(key) / str(season)
    ratings_rows = _read_csv(sdir / "ratings.csv")
    if as_of:
        # Look back: pretend the season stopped at the end of `as_of` (used for previews and tests)
        games = {gid: (dict(g, completed=False, home_score="", away_score="")
                       if g.get("date_local", "") > as_of else g) for gid, g in games.items()}
        snaps = sorted(p for p in (sdir / "ratings_history").glob("*.csv") if p.stem <= as_of)
        if snaps:
            ratings_rows = _read_csv(snaps[-1])
    meta_path = sdir / "ratings_meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    model = Model(ratings_rows, meta)

    rows = [g for g in games.values() if conf in (g["home_conf_id"], g["away_conf_id"])]
    names = {}
    base = ConferenceStandings(rows, conf, names=names, net_ranks=net_ranks or {}, ratings=model.em,
                               conference_overrides=overrides, ineligible=formats.ineligible(key, conf, season),
                               **formats.tiebreak_options(key, conf))

    # Saved predictions (the Games page numbers) for games not yet played
    preds = {}
    for path in sorted((sdir / "predictions").glob("*.csv")):
        for r in _read_csv(path):
            try:
                preds[r["game_id"]] = float(r["home_win_prob"])
            except (KeyError, ValueError, TypeError):
                pass

    remaining, played = [], []
    for g in sorted(rows, key=lambda g: (g.get("date_local", ""), g.get("time_local", ""), g["game_id"])):
        if g.get("status") in DROP_STATUSES:
            continue
        if not is_conference_game(g, base.members, overrides):
            continue
        h, a = g["home_id"], g["away_id"]
        neutral = bool(g.get("neutral_site"))
        if g["completed"] and str(g["home_score"]) != "":
            played.append({"game_id": g["game_id"], "date": g.get("date_local", ""), "home": h, "away": a,
                           "neutral": neutral, "hs": int(g["home_score"]), "as": int(g["away_score"])})
            continue
        p = preds.get(g["game_id"])
        if p is None:
            p = model.p(h, a, 0 if neutral else 1)
        remaining.append({"game_id": g["game_id"], "date": g.get("date_local", ""), "home": h, "away": a,
                          "neutral": neutral, "p_home": round(p, 3)})

    # Conference tournament games already played: {frozenset(team ids): winner}
    tourney, tourney_games = {}, []
    for g in rows:
        if g["completed"] and str(g["home_score"]) != "" and is_own_tourney(g, conf):
            h, a = g["home_id"], g["away_id"]
            hs, as_ = int(g["home_score"]), int(g["away_score"])
            tourney[frozenset((h, a))] = h if hs > as_ else a
            tourney_games.append({"d": g.get("date_local", ""), "h": h, "a": a, "hs": hs, "as": as_})

    return {"base": base, "remaining": remaining, "played": played, "model": model, "games": games,
            "fmt": formats.tournament_format(key, conf, season), "tourney_results": tourney, "tourney_games": tourney_games}


def engine_state(st):
    """The played-games counts the website's standings engine (site/assets/standings.js) starts from."""
    return {
        "members": sorted(st.members),
        "names": {t: st.name(t) for t in sorted(st.members)},
        "wins": st.wins, "losses": st.losses,
        "h2h": {f"{a}|{b}": v for (a, b), v in sorted(st.h2h.items())},
        "d1": st.d1, "overall": st.overall,
        "net": {t: r for t, r in st.net_ranks.items() if t in st.members},
        "ratings": {t: r for t, r in st.ratings.items() if t in st.members},
        "restartTwo": st.restart_when_two_remain,
        "restartAlways": st.restart_always, "useD1": st.use_d1, "lastResort": st.last_resort,
        "h2hRestart": st.h2h_restart, "roadSteps": st.road_steps, "seedWalk": st.seed_walk,
        "unequalGames": st.unequal_games, "roadWalk": st.road_walk,
        "noWalk": st.no_walk, "evenPool": st.even_pool, "oneAtATime": st.one_at_a_time,
        "h2hAllPairs": st.h2h_all_pairs, "equalGamesStop": st.equal_games_stop,
        "belowH2h": st.below_h2h, "h2hMargin": st.h2h_margin,
        "margin": {f"{a}|{b}": v for (a, b), v in sorted(st.margin.items())} if st.h2h_margin else {}, "ineligible": sorted(t for t in st.ineligible if t in st.members),
        "road": st.road, "roadH2h": {f"{a}|{b}": v for (a, b), v in sorted(st.road_h2h.items())},
    }
