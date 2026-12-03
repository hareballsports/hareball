"""Hareball ratings model: opponent- and venue-adjusted efficiency (KenPom/Torvik style).

One fit = weighted least squares over every Division I vs Division I game up to a date.

  Possessions = FGA - ORB + TO + 0.475 x FTA   (average of both teams)
  Tempo       = possessions x 40 / minutes     (minutes = 40 + 5 per overtime)
  OE          = 100 x points / possessions

  Additive model:        OE(i vs j) = mu + O_i - D_j + h x site
  Multiplicative model:  log OE(i vs j) = mu + O_i - D_j + h x site
  Tempo:                 tempo(game) = tau + t_i + t_j

  AdjO = mu + O_i, AdjD = mu - D_i, AdjEM = AdjO - AdjD, AdjT = tau + t_i
  Prediction: tempo = AdjT_i + AdjT_j - tau; score = expected OE x tempo / 100;
              win chance = normal CDF(margin / sigma)
"""

from dataclasses import dataclass, field
from datetime import date

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix


@dataclass
class Settings:
    model: str = "additive"        # "additive" or "multiplicative"
    half_life: float | None = None # recency half-life in days; None = every game counts equally
    blowout_cap: float | None = None  # c: margin where diminishing returns start; None = off
    blowout_rate: float = 1.0      # r: share of margin past c that still counts (1 = no dampening)
    stabilizer: float = 0.0        # pull toward average, in "phantom average games"; 0 = none
    k: float | None = None         # non-conference fade for the conference rating; None = national


# ---------------------------------------------------------------- game table

def settings_from_config(rcfg, conference=False):
    return Settings(model=rcfg["model"], half_life=rcfg.get("half_life_days"),
                    blowout_cap=rcfg.get("blowout_start"), blowout_rate=rcfg.get("blowout_rate", 1.0),
                    stabilizer=rcfg.get("stabilizer", 0.0),
                    k=rcfg.get("conference_fade_k") if conference else None)


def frames(games_rows, box_rows):
    """Turn the stored game and box score rows into tables the model can use."""
    g = pd.DataFrame(games_rows)
    b = pd.DataFrame(box_rows)
    if g.empty or b.empty:
        return g, b
    for c in ("home_score", "away_score", "periods"):
        g[c] = pd.to_numeric(g[c], errors="coerce")
    for c in ("pts", "opp_pts", "fgm", "fga", "fg3m", "fg3a", "ftm", "fta", "orb", "drb", "trb",
              "ast", "stl", "blk", "tov", "pf", "periods"):
        if c in b:
            b[c] = pd.to_numeric(b[c], errors="coerce")
    return g, b.dropna(subset=["fga", "orb", "tov", "fta"])


def build_game_table(games, box):
    """One row per Division I vs Division I game with possessions, tempo and both teams' points."""
    box = box.copy()
    box["poss"] = box.fga - box.orb + box.tov + 0.475 * box.fta
    home = box[box.site.isin(["H", "N"])]
    # each game has two rows; take the row whose team is the ESPN home team as "A"
    g = games[games.completed & games.home_d1 & games.away_d1].copy()
    g["game_id"] = g.game_id.astype(str)
    box["game_id"] = box.game_id.astype(str)
    box["team_id"] = box.team_id.astype(str)
    g["home_id"] = g.home_id.astype(str)
    g["away_id"] = g.away_id.astype(str)
    a = box.rename(columns=lambda c: "a_" + c)
    b = box.rename(columns=lambda c: "b_" + c)
    t = g.merge(a, left_on=["game_id", "home_id"], right_on=["a_game_id", "a_team_id"])
    t = t.merge(b, left_on=["game_id", "away_id"], right_on=["b_game_id", "b_team_id"])
    t["poss"] = (t.a_poss + t.b_poss) / 2
    t["minutes"] = 40 + 5 * (t.periods.fillna(2).astype(int) - 2)
    t["tempo"] = t.poss * 40 / t.minutes
    t["pts_a"] = t.home_score.astype(float)
    t["pts_b"] = t.away_score.astype(float)
    t["site_a"] = np.where(t.neutral_site, 0, 1)  # home team is "A"
    t["date"] = pd.to_datetime(t.date_local).dt.date
    keep = ["game_id", "date", "home_id", "away_id", "home_team", "away_team", "home_conf_id",
            "away_conf_id", "conference_game", "season_type", "note", "neutral_site",
            "poss", "minutes", "tempo", "pts_a", "pts_b", "site_a"]
    return t[keep].sort_values(["date", "game_id"]).reset_index(drop=True)


# ---------------------------------------------------------------- fitting

def is_connected(t):
    """True once every team is linked to every other through some chain of games.
    Before that (the first week or so of a season) ratings can't be compared, so we don't make them."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    teams = sorted(set(t.home_id) | set(t.away_id))
    if not teams:
        return False
    idx = {x: i for i, x in enumerate(teams)}
    g = coo_matrix((np.ones(len(t)), (t.home_id.map(idx), t.away_id.map(idx))), shape=(len(teams), len(teams)))
    return connected_components(g, directed=False)[0] == 1


@dataclass
class Fit:
    teams: list
    index: dict
    mu: float
    h: float
    off: np.ndarray      # O_i (additive: points/100; multiplicative: log units)
    deff: np.ndarray     # D_i
    tau: float
    tmp: np.ndarray      # t_i
    model: str
    settings: Settings = field(default_factory=Settings)

    def adj(self):
        """AdjO, AdjD, AdjEM, AdjT per team (points per 100 possessions)."""
        if self.model == "additive":
            adjo = self.mu + self.off
            adjd = self.mu - self.deff
        else:
            adjo = np.exp(self.mu + self.off)
            adjd = np.exp(self.mu - self.deff)
        return pd.DataFrame({"team_id": self.teams, "adj_o": adjo, "adj_d": adjd,
                             "adj_em": adjo - adjd, "adj_t": self.tau + self.tmp})

    def predict(self, a_ids, b_ids, site_a):
        """Predicted points for A and B. site_a: +1 A at home, 0 neutral, -1 A away."""
        ia = np.array([self.index.get(x, -1) for x in a_ids])
        ib = np.array([self.index.get(x, -1) for x in b_ids])
        ok = (ia >= 0) & (ib >= 0)
        ia2, ib2 = np.where(ok, ia, 0), np.where(ok, ib, 0)
        tempo = self.tau + self.tmp[ia2] + self.tmp[ib2]
        s = np.asarray(site_a, dtype=float)
        if self.model == "additive":
            oe_a = self.mu + self.off[ia2] - self.deff[ib2] + self.h * s
            oe_b = self.mu + self.off[ib2] - self.deff[ia2] - self.h * s
        else:
            oe_a = np.exp(self.mu + self.off[ia2] - self.deff[ib2] + self.h * s)
            oe_b = np.exp(self.mu + self.off[ib2] - self.deff[ia2] - self.h * s)
        pa, pb = oe_a * tempo / 100, oe_b * tempo / 100
        return np.where(ok, pa, np.nan), np.where(ok, pb, np.nan)


def _counted_points(pts_a, pts_b, cap, rate):
    """Apply diminishing returns to big margins; both teams' total points stay the same."""
    if cap is None or rate >= 1:
        return pts_a, pts_b
    m = pts_a - pts_b
    am = np.abs(m)
    counted = np.where(am > cap, cap + rate * (am - cap), am) * np.sign(m)
    mid = (pts_a + pts_b) / 2
    return mid + counted / 2, mid - counted / 2


def game_weights(t, as_of, s: Settings, conf_id=None, conf_games_played=0.0):
    w = np.ones(len(t))
    if s.half_life:
        days = np.array([(as_of - d).days for d in t.date], dtype=float)
        w *= 0.5 ** (days / s.half_life)
    if s.k is not None and conf_id is not None:
        in_conf = (t.home_conf_id.astype(str) == conf_id) & (t.away_conf_id.astype(str) == conf_id)
        w *= np.where(in_conf, 1.0, s.k / (s.k + conf_games_played))
    return w


def fit(t, as_of, s: Settings, teams=None, conf_id=None, conf_games_played=0.0):
    """Fit ratings on games in table t (already limited to before `as_of`)."""
    if teams is None:
        teams = sorted(set(t.home_id) | set(t.away_id))
    idx = {x: i for i, x in enumerate(teams)}
    n = len(teams)
    a = t.home_id.map(idx).to_numpy()
    b = t.away_id.map(idx).to_numpy()
    s_a = t.site_a.to_numpy(dtype=float)
    w = game_weights(t, as_of, s, conf_id, conf_games_played)

    pa, pb = _counted_points(t.pts_a.to_numpy(), t.pts_b.to_numpy(), s.blowout_cap, s.blowout_rate)
    oe_a = 100 * pa / t.poss.to_numpy()
    oe_b = 100 * pb / t.poss.to_numpy()
    if s.model == "multiplicative":
        oe_a, oe_b = np.log(oe_a), np.log(oe_b)

    # ---- efficiency: unknowns [mu, h, O_0..O_n-1, D_0..D_n-1]
    m = len(t)
    rows = np.repeat(np.arange(2 * m), 4)
    p = 2 + 2 * n
    cols = np.empty(8 * m, dtype=int)
    vals = np.empty(8 * m)
    # observation 1: A's offense vs B's defense
    cols[0:4 * m:4], vals[0:4 * m:4] = 0, 1
    cols[1:4 * m:4], vals[1:4 * m:4] = 1, s_a
    cols[2:4 * m:4], vals[2:4 * m:4] = 2 + a, 1
    cols[3:4 * m:4], vals[3:4 * m:4] = 2 + n + b, -1
    # observation 2: B's offense vs A's defense
    cols[4 * m::4], vals[4 * m::4] = 0, 1
    cols[4 * m + 1::4], vals[4 * m + 1::4] = 1, -s_a
    cols[4 * m + 2::4], vals[4 * m + 2::4] = 2 + b, 1
    cols[4 * m + 3::4], vals[4 * m + 3::4] = 2 + n + a, -1
    X = csr_matrix((vals, (rows, cols)), shape=(2 * m, p))
    y = np.concatenate([oe_a, oe_b])
    ww = np.concatenate([w, w])
    XtW = X.T.multiply(ww)
    A = (XtW @ X).toarray()
    rhs = XtW @ y
    # stabilizer: pull O and D toward 0 (the national average)
    if s.stabilizer > 0:
        A[2:, 2:] += np.eye(2 * n) * s.stabilizer
    # identifiability: average O = 0 and average D = 0
    big = 1e3 * max(ww.sum() / n, 1.0)
    for start in (2, 2 + n):
        v = np.zeros(p)
        v[start:start + n] = 1
        A += big * np.outer(v, v)
    sol = _solve(A, rhs)
    mu, h, off, deff = sol[0], sol[1], sol[2:2 + n], sol[2 + n:]

    # ---- tempo: unknowns [tau, t_0..t_n-1], tempo = tau + t_a + t_b
    rows2 = np.repeat(np.arange(m), 3)
    cols2 = np.empty(3 * m, dtype=int)
    cols2[0::3], cols2[1::3], cols2[2::3] = 0, 1 + a, 1 + b
    X2 = csr_matrix((np.ones(3 * m), (rows2, cols2)), shape=(m, 1 + n))
    Xt2 = X2.T.multiply(w)
    A2 = (Xt2 @ X2).toarray()
    rhs2 = Xt2 @ t.tempo.to_numpy()
    if s.stabilizer > 0:
        A2[1:, 1:] += np.eye(n) * s.stabilizer
    v = np.zeros(1 + n)
    v[1:] = 1
    A2 += 1e3 * max(w.sum() / n, 1.0) * np.outer(v, v)
    sol2 = _solve(A2, rhs2)
    return Fit(teams, idx, mu, h, off, deff, sol2[0], sol2[1:], s.model, s)


def _solve(A, rhs):
    """Fast exact solve; falls back to least squares if the schedule isn't fully connected yet."""
    try:
        sol = np.linalg.solve(A, rhs)
        if np.all(np.isfinite(sol)):
            return sol
    except np.linalg.LinAlgError:
        pass
    return np.linalg.lstsq(A, rhs, rcond=None)[0]
