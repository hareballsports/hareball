"""Simulated seasons for a conference: where each team can finish, and tournament odds.

How it works:
  - Played conference games count as they happened.
  - Each remaining conference game is decided by a random draw using the model's win chance
    (the same chance shown on the Games page).
  - The final standings are worked out with the official tiebreakers (see standings.py);
    a tie that only the NCAA NET can break is ordered by Hareball rating.
  - The conference tournament is then played out on neutral courts with the same model.
    Tournament games that have already been played keep their real result.
This is repeated many times (10,000 by default) and we count how often each thing happens.
The random draws start from a fixed seed, so the same data always gives the same numbers.
"""

import csv
import json
import math
import re
from pathlib import Path

from . import formats, storage
from .standings import ConferenceStandings, is_conference_game

DROP_STATUSES = {"Postponed", "Canceled", "Cancelled", "Removed"}
DEFAULT_SIMS = 10_000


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


def conference_inputs(key, sport, season, games, net_ranks=None, overrides=None):
    """Everything the simulation and the scenario sandbox need for one season.

    Returns a dict with: base (ConferenceStandings of played games), remaining (list of
    {game_id, date, home, away, neutral, p_home}), played (list of conference games played),
    model (Model), fmt (tournament format or None), tourney_results ({frozenset: winner_id})."""
    conf = sport["focus_conference_id"]
    sdir = storage.sport_dir(key) / str(season)
    ratings_rows = _read_csv(sdir / "ratings.csv")
    meta_path = sdir / "ratings_meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    model = Model(ratings_rows, meta)

    rows = [g for g in games.values() if conf in (g["home_conf_id"], g["away_conf_id"])]
    names = {}
    base = ConferenceStandings(rows, conf, names=names, net_ranks=net_ranks or {}, ratings=model.em,
                               conf_name=sport["focus_conference_name"], conference_overrides=overrides,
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
    tourney = {}
    own = re.compile(rf"{re.escape(sport['focus_conference_name'])}.*(tournament|championship)", re.IGNORECASE)
    for g in rows:
        if g["completed"] and str(g["home_score"]) != "" and own.search(g.get("note", "") or ""):
            h, a = g["home_id"], g["away_id"]
            tourney[frozenset((h, a))] = h if int(g["home_score"]) > int(g["away_score"]) else a

    return {"base": base, "remaining": remaining, "played": played, "model": model,
            "fmt": formats.tournament_format(key, conf, season), "tourney_results": tourney}


def play_bracket(fmt, seeds, pick):
    """Play the bracket. seeds: team ids, seed 1 first. pick(a, b) -> winner.
    Returns (reached, champion): reached[team] = last round index the team played in."""
    winners, reached = {}, {}
    for gid, rnd, top, bottom in fmt["games"]:
        teams = []
        for slot in (top, bottom):
            if slot[0] == "seed":
                teams.append(seeds[slot[1] - 1] if slot[1] <= len(seeds) else None)
            else:
                teams.append(winners.get(slot[1]))
        a, b = teams
        for t in (a, b):
            if t is not None:
                reached[t] = rnd
        if a is None or b is None:
            winners[gid] = a or b
            continue
        winners[gid] = pick(a, b)
    champion = winners.get(fmt["games"][-1][0])
    return reached, champion


def run(inputs, n=DEFAULT_SIMS, seed=2027):
    """Simulate n seasons. Returns {"seed_counts": {team: [count per seed]},
    "round_counts": {team: [count reached per round] + [champion count]}, "sims": n}."""
    base, remaining, model, fmt = inputs["base"], inputs["remaining"], inputs["model"], inputs["fmt"]
    tourney = inputs["tourney_results"]
    teams = sorted(base.members)
    size = len(teams)
    rounds = len(fmt["round_names"]) if fmt else 0
    seed_counts = {t: [0] * size for t in teams}
    round_counts = {t: [0] * (rounds + 1) for t in teams}

    import numpy as np  # only needed here, so the website build doesn't need numpy

    rng = np.random.default_rng(seed)
    p_home = np.array([g["p_home"] for g in remaining], dtype=float)
    draws = rng.random((n, len(remaining))) < p_home  # True = home team wins
    t_draws = rng.random((n, max(len(fmt["games"]) if fmt else 0, 1)))

    # Neutral-court chances for every pair, computed once
    pair = {}
    for a in teams:
        for b in teams:
            if a != b:
                pair[(a, b)] = model.p(a, b, 0)

    base.with_notes = False
    no_games = not remaining
    fixed_order = base.order() if no_games else None

    for i in range(n):
        if no_games:
            order = fixed_order
        else:
            results = [(g["home"], g["away"]) if draws[i, j] else (g["away"], g["home"])
                       for j, g in enumerate(remaining)]
            st = base.with_results(results)
            order = st.order()
        for pos, t in enumerate(order):
            seed_counts[t][pos] += 1
        if fmt:
            k = [0]
            row = t_draws[i]

            def pick(a, b):
                real = tourney.get(frozenset((a, b)))
                j = k[0]
                k[0] += 1
                if real:
                    return real
                return a if row[j] < pair[(a, b)] else b

            reached, champ = play_bracket(fmt, order, pick)
            for t, r in reached.items():
                for rr in range(r + 1):
                    round_counts[t][rr] += 1
            if champ:
                round_counts[champ][rounds] += 1
    base.with_notes = True
    return {"seed_counts": seed_counts, "round_counts": round_counts, "sims": n}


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
    }
