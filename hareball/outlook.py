"""The conference outlook: where each team can finish, tournament odds, clinch marks and paths.

Two ways of counting, depending on how many conference games are left:
  - Exact (EXACT_MAX games or fewer): every possible combination of winners is checked, each
    weighted by the model's chances. The odds are exact, and "can't finish here" is certain.
  - Simulated (more games left): 10,000 random seasons drawn with the model's chances.
    Clinch marks then come from a win-count check, which is always safe (never claims a
    clinch that isn't real), but may confirm one a little later than the exact check would.
The tournament is worked out exactly for each finish (no random draws), on neutral courts.
"""

import os
from fractions import Fraction
from multiprocessing import Pool

import numpy as np

from hareball import formats

DEFAULT_SIMS = 10_000
EXACT_MAX = 20        # conference games left at which we switch to checking every outcome
SCENARIO_MAX = 10     # games left at which the full scenario table is listed (2^10 = 1,024 rows)

_WORK = {}  # shared with worker processes


def _orders(chunk):
    """Final standings order (positions) and conference wins for a block of outcomes."""
    base, remaining, teams = _WORK["base"], _WORK["remaining"], _WORK["teams"]
    idx = {t: i for i, t in enumerate(teams)}
    pos = np.zeros((len(chunk), len(teams)), dtype=np.int16)
    wins = np.zeros((len(chunk), len(teams)), dtype=np.int16)
    for r, row in enumerate(chunk):
        results = [((g["home"], g["away"]) if row[j] else (g["away"], g["home"])) + (None if g["neutral"] else g["home"],)
                   for j, g in enumerate(remaining)]
        st = base.with_results(results)
        for p, t in enumerate(st.order()):
            pos[r, idx[t]] = p
        for t in teams:
            wins[r, idx[t]] = st.wins[t]
    return pos, wins


def _bracket_odds(fmt, seeds, p, real):
    """Exact chance of each team reaching each round, and winning it all, for one seeding."""
    if fmt.get("pools"):
        return _reseeded_odds(fmt, seeds, p, real)
    rounds = len(fmt["round_names"])
    reach = {}
    winner = {}
    for gid, rnd, top, bottom in fmt["games"]:
        sides = []
        for slot in (top, bottom):
            if slot[0] == "seed":
                t = seeds[slot[1] - 1] if slot[1] <= len(seeds) else None
                sides.append({t: 1.0} if t else {})
            else:
                sides.append(winner[slot[1]])
        a, b = sides
        for dist in (a, b):
            for t, q in dist.items():
                reach.setdefault(t, [0.0] * (rounds + 1))[rnd] += q
        out = {}
        for t, qa in a.items():
            for u, qb in b.items():
                r = real.get(frozenset((t, u)))
                pt = (1.0 if r == t else 0.0) if r else p[(t, u)]
                out[t] = out.get(t, 0) + qa * qb * pt
                out[u] = out.get(u, 0) + qa * qb * (1 - pt)
        if not b:
            out = dict(a)
        elif not a:
            out = dict(b)
        winner[gid] = out
    for t, q in winner[fmt["games"][-1][0]].items():
        reach.setdefault(t, [0.0] * (rounds + 1))[rounds] += q
    # A team with a bye counts as having "reached" the earlier rounds too
    for t, v in reach.items():
        first = next((i for i, x in enumerate(v) if x > 0), rounds)
        for i in range(first):
            v[i] = v[first]
    return reach


def _reseeded_odds(fmt, seeds, p, real):
    """_bracket_odds for a bracket that reseeds: who plays whom depends on earlier results, so every
    path through the bracket is followed (2^games at most; 1,024 for the Horizon League). A team still
    alive counts as reaching every round up to its next game, byes included."""
    rounds = len(fmt["round_names"])
    games = fmt["games"]
    seed_of = {t: i + 1 for i, t in enumerate(seeds) if t}
    pools = fmt["pools"]
    reach = {}
    winners, last = {}, {}

    def who(slot):
        if slot[0] == "seed":
            return seeds[slot[1] - 1] if slot[1] <= len(seeds) else None
        if slot[0] == "winner":
            return winners.get(slot[1])
        pool = [who(x) for x in pools[slot[1]]]
        return None if None in pool else sorted(pool, key=seed_of.__getitem__)[slot[2] - 1]

    def credit(t, upto, q):
        v = reach.setdefault(t, [0.0] * (rounds + 1))
        for k in range(last.get(t, -1) + 1, upto + 1):
            v[k] += q

    def walk(i, q):
        if i == len(games):
            credit(winners[games[-1][0]], rounds, q)
            return
        gid, rnd, top, bottom = games[i]
        a, b = who(top), who(bottom)
        saved = {t: last.get(t, -1) for t in (a, b) if t}
        for t in saved:
            credit(t, rnd, q)
            last[t] = rnd
        if not a or not b:              # a bye: whoever is there moves on
            winners[gid] = a or b
            walk(i + 1, q)
        else:
            r = real.get(frozenset((a, b)))
            pa = (1.0 if r == a else 0.0) if r else p[(a, b)]
            for t, pt in ((a, pa), (b, 1 - pa)):
                if pt > 0:
                    winners[gid] = t
                    walk(i + 1, q * pt)
        winners.pop(gid, None)
        for t, v in saved.items():
            last[t] = v

    walk(0, 1.0)
    return reach


def _bounds(base, remaining):
    """Best and worst possible finishing spot for each team, from win counts alone (always safe).
    Teams barred from the conference tournament are always seeded behind everyone else."""
    left = {t: 0 for t in base.members}
    for g in remaining:
        left[g["home"]] += 1
        left[g["away"]] += 1

    def pct(w, l):
        return Fraction(w, w + l) if w + l else Fraction(1, 2)

    lo = {t: pct(base.wins[t], base.losses[t] + left[t]) for t in base.members}   # loses out
    hi = {t: pct(base.wins[t] + left[t], base.losses[t]) for t in base.members}   # wins out
    out = {}
    barred = base.ineligible & set(base.members)
    for t in base.members:
        group = barred if t in barred else set(base.members) - barred
        ahead = len(base.members) - len(barred) if t in barred else 0
        surely_above = sum(1 for o in group if o != t and lo[o] > hi[t])
        maybe_above = sum(1 for o in group if o != t and hi[o] >= lo[t])
        out[t] = (ahead + surely_above, ahead + maybe_above)  # 0-based best and worst spot
    title = {}
    for t in base.members:
        others = [o for o in base.members if o != t]
        if any(lo[o] > hi[t] for o in others):
            title[t] = "eliminated"
        elif all(hi[o] < lo[t] for o in others):
            title[t] = "outright"
        elif all(hi[o] <= lo[t] for o in others):
            title[t] = "share"
        else:
            title[t] = None
    return out, title


def analyze(inputs, n_sims=DEFAULT_SIMS, seed=2027, exact_max=EXACT_MAX, scenario_max=SCENARIO_MAX, workers=None):
    base, remaining, model, fmt = inputs["base"], inputs["remaining"], inputs["model"], inputs["fmt"]
    teams = sorted(base.members)
    nt, k = len(teams), len(remaining)
    p_home = np.array([g["p_home"] for g in remaining], dtype=float)

    exact = k <= exact_max
    if exact:
        n = 1 << k
        grid = ((np.arange(n)[:, None] >> np.arange(k)[None, :]) & 1).astype(bool) if k else np.zeros((1, 0), bool)
        weights = np.prod(np.where(grid, p_home, 1 - p_home), axis=1) if k else np.ones(1)
    else:
        rng = np.random.default_rng(seed)
        grid = rng.random((n_sims, k)) < p_home
        weights = np.full(n_sims, 1.0 / n_sims)
    weights = weights / weights.sum()

    # Final standings for every outcome (split across processors when there are many)
    base.with_notes = False
    _WORK.update(base=base, remaining=remaining, teams=teams)
    rows = len(grid)
    workers = workers or min(os.cpu_count() or 1, 8)
    if rows >= 20_000 and workers > 1:
        chunks = np.array_split(grid, workers * 4)
        with Pool(workers) as pool:
            parts = pool.map(_orders, chunks)
        pos = np.vstack([a for a, _ in parts])
        wins = np.vstack([b for _, b in parts])
    else:
        pos, wins = _orders(grid)
    base.with_notes = True

    # ---- finishing spots
    seed_pct = np.zeros((nt, nt))
    seed_count = np.zeros((nt, nt), dtype=np.int64)
    for s in range(nt):
        hit = pos == s
        seed_pct[:, s] = 100 * (weights @ hit)
        seed_count[:, s] = hit.sum(axis=0)

    # ---- regular-season title (best conference record; ties share it)
    best = wins.max(axis=1, keepdims=True)
    top = wins == best
    alone = top & (top.sum(axis=1, keepdims=True) == 1)
    title_share = 100 * (weights @ top)
    title_alone = 100 * (weights @ alone)

    # ---- tournament odds, exact for each distinct seeding
    rounds = len(fmt["round_names"]) if fmt else 0
    round_pct = np.zeros((nt, rounds + 1))
    if fmt:
        pair = {(a, b): model.p(a, b, 0) for a in teams for b in teams if a != b}
        cache = {}
        tindex = {t: i for i, t in enumerate(teams)}
        for r in range(rows):
            key = pos[r].tobytes()
            if key not in cache:
                seeds = [None] * nt
                for i, pp in enumerate(pos[r]):
                    seeds[pp] = teams[i]
                cache[key] = _bracket_odds(fmt, seeds, pair, inputs["tourney_results"])
            for t, v in cache[key].items():
                round_pct[tindex[t]] += weights[r] * 100 * np.array(v)

    # ---- what's possible (certain): exact outcomes when counted, otherwise win-count bounds
    bounds, title_bounds = _bounds(base, remaining)
    possible = {}
    for i, t in enumerate(teams):
        if exact:
            spots = [s for s in range(nt) if seed_count[i, s] > 0]
            possible[t] = (min(spots), max(spots))
        else:
            possible[t] = bounds[t]
    barred = sorted(base.ineligible & set(teams))
    goals = formats.milestones(fmt, nt - len(barred))
    marks = {}
    for i, t in enumerate(teams):
        lo, hi = possible[t]
        m = {}
        for goal in goals if t not in barred else []:
            if hi < goal["n"]:
                m[goal["key"]] = "clinched"
            elif lo >= goal["n"]:
                m[goal["key"]] = "eliminated"
        if exact:
            if alone[:, i].all():
                m["title"] = "outright"
            elif top[:, i].all():
                m["title"] = "share"
            elif not top[:, i].any():
                m["title"] = "eliminated"
        elif title_bounds[t]:
            m["title"] = title_bounds[t]
        marks[t] = m

    # ---- paths: each remaining game's effect on every team (average seed and milestone odds)
    paths = {}
    if k:
        w_home = grid * weights[:, None]                       # outcome weight when home team wins
        w_away = (~grid) * weights[:, None]
        p_h, p_a = w_home.sum(axis=0), w_away.sum(axis=0)
        seat = pos.astype(float) + 1
        avg_h = (w_home.T @ seat) / np.where(p_h > 0, p_h, 1)[:, None]   # games x teams
        avg_a = (w_away.T @ seat) / np.where(p_a > 0, p_a, 1)[:, None]
        mil = {}
        for goal in goals:
            inside = (pos < goal["n"]).astype(float)
            mil[goal["key"]] = ((w_home.T @ inside) / np.where(p_h > 0, p_h, 1)[:, None],
                                (w_away.T @ inside) / np.where(p_a > 0, p_a, 1)[:, None])
        for i, t in enumerate(teams):
            rowsout = []
            for j, g in enumerate(remaining):
                entry = {"id": g["game_id"], "h": [round(avg_h[j, i], 2)] + [round(100 * mil[goal["key"]][0][j, i], 1) for goal in goals],
                         "a": [round(avg_a[j, i], 2)] + [round(100 * mil[goal["key"]][1][j, i], 1) for goal in goals]}
                entry["swing"] = round(abs(avg_h[j, i] - avg_a[j, i]), 3)
                rowsout.append(entry)
            mine = [e for e, g in zip(rowsout, remaining) if t in (g["home"], g["away"])]
            others = sorted((e for e, g in zip(rowsout, remaining) if t not in (g["home"], g["away"])),
                            key=lambda e: -e["swing"])[:8]
            paths[t] = {"mine": mine, "root": [e for e in others if e["swing"] >= 0.01]}

    # ---- the full list of scenarios when few games are left
    scenarios = None
    if exact and k <= scenario_max:
        scenarios = []
        for r in range(rows):
            order = [None] * nt
            for i, pp in enumerate(pos[r]):
                order[pp] = teams[i]
            scenarios.append({"w": [int(b) for b in grid[r]], "order": order, "p": round(100 * float(weights[r]), 4)})
        scenarios.sort(key=lambda x: -x["p"])

    return {
        "exact": exact, "outcomes": int(rows), "sims": None if exact else n_sims,
        "games_left": k,
        "milestones": goals,   # this conference's own (paths list a chance for each, in this order)
        "barred": barred,      # not eligible for the conference tournament, so no seed
        "teams": {t: {"seed": [round(x, 2) for x in seed_pct[i]],
                      "count": [int(x) for x in seed_count[i]] if exact else None,
                      "rounds": [round(x, 2) for x in round_pct[i]],
                      "title": [round(float(title_share[i]), 2), round(float(title_alone[i]), 2)],
                      "possible": list(possible[t]), "marks": marks[t]}
                  for i, t in enumerate(teams)},
        "paths": paths,
        "scenarios": scenarios,
        "remaining": [{"id": g["game_id"], "d": g["date"], "h": g["home"], "a": g["away"], "p": g["p_home"]}
                      for g in remaining],
    }
