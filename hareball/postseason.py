"""Postseason tournaments (NCAA Tournament, NIT, College Basketball Crown, CBI) and game tags.

Everything here is worked out from the games ESPN lists, so nothing needs typing in each March:
  - A game belongs to a tournament by ESPN's note, e.g. "NCAA Men's Basketball Championship -
    East Region - 1st Round" or "NIT - Quarterfinal". A tournament ESPN never lists (say the CBI
    is cancelled) simply doesn't show.
  - NCAA Tournament: ESPN gives each team's seed and region, so the whole bracket is known from
    Selection Sunday. Round-by-round odds are exact (every outcome weighed by the ratings model),
    on neutral courts. The scoreboard doesn't say which regions meet in the Final Four, so the
    data job reads it from ESPN's bracket page once, after Selection Sunday, and saves it
    (data/<sport>/<season>/ncaa_bracket.json; never fetched again that season). If that page
    can't be read, type it in the Overrides tab (field final_four, value like "East-South");
    without either, Final and Champion odds average the three possible pairings.
  - NIT, Crown, CBI: ESPN gives no seeds or bracket, only each game once it's scheduled. The page
    shows the games round by round (winners line up next to their next game once it's set), each
    team's chance to win its next game, and title odds once the last four teams are paired up.
    Home court follows ESPN's flag for each scheduled game (NIT games are mostly on campus).
  - Conference tournament games are tagged too ("Big Ten Tourney"), for the Games and Team pages.
"""

import re
from datetime import datetime
from itertools import product
from zoneinfo import ZoneInfo

from . import config

NCAA_NOTE = "NCAA Men's Basketball Championship"

# key, page name, short tag, how ESPN's note starts (postseason games only)
TOURNAMENTS = [
    {"key": "ncaa", "name": "NCAA Tournament", "short": "NCAA", "match": re.compile(r"^NCAA Men's Basketball Championship\b")},
    {"key": "nit", "name": "NIT", "short": "NIT", "match": re.compile(r"^NIT\b(?! Season)")},
    {"key": "crown", "name": "College Basketball Crown", "short": "Crown", "match": re.compile(r"^College Basketball Crown\b")},
    {"key": "cbi", "name": "CBI", "short": "CBI", "match": re.compile(r"^(CBI\b|College Basketball Invitational\b)")},
]
CONF_TOURNEY = re.compile(r"tournament|championship|playoffs", re.IGNORECASE)

# NCAA rounds: -1 Opening Round (First Four before 2027), 0 first round ... 5 national championship
NCAA_ROUNDS = ["First round", "Second round", "Sweet 16", "Elite 8", "Final Four", "Championship"]
REACH_COLS = ["First round", "Second round", "Sweet 16", "Elite 8", "Final Four", "Final", "Champion"]
FIRST_ROUND_PAIRS = [(1, 16), (8, 9), (5, 12), (4, 13), (6, 11), (3, 14), (7, 10), (2, 15)]
REGION_ORDER = ["East", "South", "West", "Midwest"]

LOCAL = ZoneInfo(config.TIMEZONE)
UTC = ZoneInfo("UTC")


# ---------------------------------------------------------------- which event a game belongs to

def tournament_of(g):
    """The postseason tournament dict for a game, or None."""
    if g.get("season_type") != "Postseason":
        return None
    note = g.get("note", "") or ""
    return next((t for t in TOURNAMENTS if t["match"].search(note)), None)


def is_conf_tourney(g):
    """A conference's own tournament: both teams in the same conference, February to April, with a
    tournament note. (The month check keeps out early-season events between two members, such as
    Kansas vs Houston in the "Players Era 8 - Championship", Nov. 2026.)"""
    return ((g.get("date_local") or "")[5:7] in ("02", "03", "04") and bool(g.get("conference_game")) and g.get("home_conf_id") and g.get("home_conf_id") == g.get("away_conf_id")
            and g.get("season_type") != "Postseason" and bool(CONF_TOURNEY.search(g.get("note", "") or "")))


def tag(g, conf_name):
    """Short label for the Games and Team pages: {"t": "Big Ten Tourney", "k": "conf"} / {"t": "NCAA", "k": "post"}."""
    t = tournament_of(g)
    if t:
        return {"t": t["short"], "k": "post", "key": t["key"]}
    if is_conf_tourney(g):
        return {"t": f"{conf_name(g['home_conf_id'])} Tourney", "k": "conf"}
    return None


def round_label(note):
    """The round part of a game's note, e.g. "Quarterfinal" or "Sweet 16"."""
    if " - " in note:
        return note.split(" - ")[-1].strip()
    return open_round(note)


def conference_tourney_results(games):
    """{team_id: {"conf_id", "name", "games", "alive", "champion", "lost_in"}} from each conference's own tournament."""
    by_conf = {}
    for g in games:
        if is_conf_tourney(g) and g.get("on_schedule", True):
            by_conf.setdefault(g["home_conf_id"], []).append(g)
    out = {}
    for conf, gs in by_conf.items():
        gs.sort(key=sort_key)
        played = [g for g in gs if g.get("completed") and len(ids_of(g)) == 2]
        title = gs[-1] if gs and ("final" in round_label(gs[-1]["note"]).lower() or "championship" in round_label(gs[-1]["note"]).lower()) else None
        champ = winner(title) if title is not None and title.get("completed") and len(ids_of(title)) == 2 else None
        name = re.split(r" - ", gs[0]["note"])[0].strip() if gs else ""
        for g in gs:
            for t in ids_of(g):
                e = out.setdefault(t, {"conf_id": conf, "name": name, "games": 0, "alive": True, "champion": t == champ})
                if g in played:
                    e["games"] += 1
                    if winner(g) != t:
                        e["alive"], e["lost_in"] = False, round_label(g["note"])
        if champ:
            for t, e in out.items():
                if e["conf_id"] == conf and t != champ:
                    e["alive"] = False
    return out


def is_tourney_day_game(g):
    return bool(tournament_of(g) or is_conf_tourney(g))


# ---------------------------------------------------------------- helpers

def real(tid):
    return bool(tid) and not str(tid).startswith("-")


def ids_of(g):
    return [t for t in (g.get("home_id"), g.get("away_id")) if real(t)]


def score(g, tid):
    return int(g["home_score"]) if tid == g["home_id"] else int(g["away_score"])


def winner(g):
    return g["home_id"] if int(g["home_score"]) > int(g["away_score"]) else g["away_id"]


def start_utc(g):
    try:
        dt = datetime.strptime(f"{g['date_local']} {g['time_local']}", "%Y-%m-%d %I:%M %p").replace(tzinfo=LOCAL)
        return dt.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    except (ValueError, KeyError):
        return None


def ncaa_round(note):
    last = note.split(" - ")[-1].lower()
    if "first four" in last or "opening" in last:
        return -1
    for k, words in ((0, ("1st round", "first round")), (1, ("2nd round", "second round")), (2, ("sweet",)),
                     (3, ("elite",)), (4, ("final four",)), (5, ("championship",))):
        if any(w in last for w in words):
            return k
    return None


def ncaa_region(note):
    m = re.search(r"-\s*([A-Za-z ]+?) Region", note)
    return m.group(1).strip() if m else None


def open_round(note):
    """Round name for the NIT, Crown and CBI, e.g. "Quarterfinal" or "Championship"."""
    if " - " in note:
        return note.split(" - ")[-1].strip()
    m = re.search(r"(Championship|Final)( Game)?$", note)
    return "Championship" if m else note


def sort_key(g):
    return (g.get("date_local", ""), datetime.strptime(g["time_local"], "%I:%M %p").time() if g.get("time_local") else datetime.min.time(), g["game_id"])


class Ctx:
    """Shared inputs: the model for win chances, team names, and which games count as played."""

    def __init__(self, model, names, as_of=None):
        self.model, self.names, self.as_of = model, names, as_of

    def done(self, g):
        return bool(g.get("completed")) and (not self.as_of or g["date_local"] <= self.as_of)

    def p(self, a, b, site=0):
        return self.model.p(a, b, site)

    def margin(self, a, b, site=0):
        return self.model.margin(a, b, site)


def site_for(g, a):
    """1 if team a is at home in game g, -1 if away, 0 on a neutral court (or no game row)."""
    if not g or g.get("neutral_site"):
        return 0
    return 1 if g.get("home_id") == a else -1 if g.get("away_id") == a else 0


# ---------------------------------------------------------------- NCAA Tournament

def _play(ctx, done, rows_by_pair, dA, dB):
    """Combine two distributions of who reaches a game into the distribution of its winner."""
    out = {}
    for t, qa in dA.items():
        for u, qb in dB.items():
            if qa * qb == 0:
                continue
            g = done.get(frozenset((t, u)))
            if g:
                pt = 1.0 if winner(g) == t else 0.0
            else:
                pt = ctx.p(t, u, site_for(rows_by_pair.get(frozenset((t, u))), t))
            out[t] = out.get(t, 0) + qa * qb * pt
            out[u] = out.get(u, 0) + qa * qb * (1 - pt)
    return out


def ncaa(ctx, games, overrides=None):
    """The NCAA Tournament page data, or None when ESPN lists no NCAA games."""
    rows = [g for g in games if (tournament_of(g) or {}).get("key") == "ncaa" and g.get("on_schedule", True)]
    if not rows:
        return None
    seed, region = {}, {}
    for g in rows:
        reg = ncaa_region(g["note"])
        for s in ("home", "away"):
            t = g[f"{s}_id"]
            if real(t) and str(g.get(f"{s}_seed", "")).strip():
                seed[t] = int(g[f"{s}_seed"])
                if reg:
                    region[t] = reg
    regions = [r for r in REGION_ORDER if r in region.values()] + sorted(set(region.values()) - set(REGION_ORDER))
    if len(regions) != 4:
        return None
    done = {frozenset(ids_of(g)): g for g in rows if ctx.done(g) and len(ids_of(g)) == 2}
    by_pair = {frozenset(ids_of(g)): g for g in rows if len(ids_of(g)) == 2}

    # Final Four pairing: from the semifinal games once set, else ESPN's bracket page (saved once
    # per season by the data job), else the Overrides tab, else unknown
    pairing = None
    semis = [g for g in rows if ncaa_round(g["note"]) == 4 and len(ids_of(g)) == 2]
    if len(semis) == 2:
        pairing = [tuple(region.get(t) for t in ids_of(g)) for g in sorted(semis, key=sort_key)]
    elif overrides and overrides.get("_quarters"):
        # Saved from ESPN's bracket page: quarters 1 and 2 meet, then 3 and 4
        quarter = []
        for ids in overrides["_quarters"]:
            seen = [region[t] for t in ids if t in region]
            quarter.append(max(set(seen), key=seen.count) if seen else None)
        if sorted(q for q in quarter if q) == sorted(regions):
            pairing = [(quarter[0], quarter[1]), (quarter[2], quarter[3])]
    if not pairing and overrides and overrides.get("final_four"):
        a, b = [x.strip().title() for x in overrides["final_four"].replace("/", "-").split("-")][:2]
        if a in regions and b in regions and a != b:
            rest = [r for r in regions if r not in (a, b)]
            pairing = [(a, b), tuple(rest)]
    if pairing:
        regions = [pairing[0][0], pairing[0][1], pairing[1][0], pairing[1][1]]

    # Rows not yet matched to a bracket game, by (region, round): used for time/TV of games still TBD
    unmatched = {}
    for g in sorted(rows, key=sort_key):
        k = ncaa_round(g["note"])
        unmatched.setdefault((ncaa_region(g["note"]) if k is not None and k < 4 else None, k), []).append(g)

    def find_row(reg, k, cands, feeders=None):
        pool = unmatched.get((reg if k < 4 else None, k), [])
        cset = set(cands)
        exact = [g for g in pool if ids_of(g) and set(ids_of(g)) <= cset]
        pick = exact[0] if exact else None
        if not pick and feeders:  # second round: same arena as its two first-round games
            venues = {f.get("venue") for f in feeders if f}
            same = [g for g in pool if not ids_of(g) and g.get("venue") in venues]
            pick = same[0] if len(same) == 1 else None  # two pods of one region at one arena: can't tell
        if not pick:
            blanks = [g for g in pool if not ids_of(g)]
            others = [g for g in pool if ids_of(g)]
            pick = blanks[0] if len(blanks) == 1 and not others else None
        if pick:
            pool.remove(pick)
        return pick

    reach = {}

    def addr(d, k):
        for t, q in d.items():
            reach.setdefault(t, [0.0] * 7)[k] += q

    def box(dA, dB, row, k):
        out = {"when": start_utc(row) if row else None, "tv": (row or {}).get("tv", ""), "slots": []}
        A = [t for t, q in dA.items() if q > 1e-9]
        B = [t for t, q in dB.items() if q > 1e-9]
        fin = done.get(frozenset((A[0], B[0]))) if len(A) == 1 and len(B) == 1 else None
        if fin:
            out["final"] = True
            for t in (A[0], B[0]):
                out["slots"].append({"id": t, "score": score(fin, t), "won": winner(fin) == t})
            return out
        win = _play(ctx, done, by_pair, dA, dB)
        for d, ids in ((dA, A), (dB, B)):
            ids = sorted(ids, key=lambda t: -d[t])
            out["slots"].append({"ids": ids, "p": round(sum(win.get(t, 0) for t in ids) * 100, 1)})
        # A prediction when both teams are known, or (first round) one side is an Opening Round game
        if (len(A) == 1 and len(B) == 1) or (k == 0 and min(len(A), len(B)) == 1 and max(len(A), len(B)) == 2):
            m = sum(dA[t] * dB[u] * ctx.margin(t, u, site_for(row, t)) for t in A for u in B)
            fav = 0 if m >= 0 else 1
            out["pick"] = {"side": fav, "by": round(abs(m), 1)}
        else:
            out["likely"] = [max(A, key=lambda t: dA[t]), max(B, key=lambda t: dB[t])]
        return out

    views = {}
    # Opening Round: seed lines with two teams in a region
    opening, slot_dist = [], {}
    for reg in regions:
        lines = {}
        for t, r in region.items():
            if r == reg:
                lines.setdefault(seed[t], []).append(t)
        for s, ts in lines.items():
            if len(ts) == 2:
                ts = sorted(ts)
                row = find_row(reg, -1, ts) or by_pair.get(frozenset(ts))
                dA, dB = {ts[0]: 1.0}, {ts[1]: 1.0}
                b = box(dA, dB, row, -1)
                win = _play(ctx, done, by_pair, dA, dB)
                slot_dist[(reg, s)] = win
                opp = next((o for a, o in FIRST_ROUND_PAIRS + [(o, a) for a, o in FIRST_ROUND_PAIRS] if a == s), None)
                b["feeds"] = {"region": reg, "seed": opp, "opp": (lines.get(opp) or [None])[0]}
                opening.append((row and sort_key(row), b))
                for t in ts:
                    reach.setdefault(t, [0.0] * 7)
                    reach[t][0] = win.get(t, 0)
            elif len(ts) == 1:
                slot_dist[(reg, s)] = {ts[0]: 1.0}
                addr({ts[0]: 1.0}, 0)
    if opening:
        views["Opening Round"] = [{"name": "Opening Round", "games": [b for _, b in sorted(opening, key=lambda x: x[0] or ())]}]

    reg_win = {}
    for reg in regions:
        level = [(slot_dist.get((reg, a), {}), slot_dist.get((reg, b), {})) for a, b in FIRST_ROUND_PAIRS]
        cols, k, prev_rows = [], 0, None
        while True:
            games_k, winners, rows_k = [], [], []
            for i, (dA, dB) in enumerate(level):
                cands = [t for t in list(dA) + list(dB)]
                feeders = prev_rows[2 * i:2 * i + 2] if prev_rows and k == 1 else None
                row = find_row(reg, k, cands, feeders)
                rows_k.append(row)
                games_k.append(box(dA, dB, row, k))
                winners.append(_play(ctx, done, by_pair, dA, dB))
            cols.append({"name": NCAA_ROUNDS[k], "games": games_k})
            for w in winners:
                addr(w, k + 1)
            prev_rows = rows_k
            if len(winners) == 1:
                reg_win[reg] = winners[0]
                break
            level = [(winners[j], winners[j + 1]) for j in range(0, len(winners), 2)]
            k += 1
        views[reg] = cols

    # Final Four and championship (averaged over the possible pairings if not known yet)
    pairings = [pairing] if pairing else [[(regions[0], x), tuple(r for r in regions[1:] if r != x)] for x in regions[1:]]
    w = 1 / len(pairings)
    for pr in pairings:
        s1 = _play(ctx, done, by_pair, reg_win[pr[0][0]], reg_win[pr[0][1]])
        s2 = _play(ctx, done, by_pair, reg_win[pr[1][0]], reg_win[pr[1][1]])
        addr({t: q * w for t, q in s1.items()}, 5)
        addr({t: q * w for t, q in s2.items()}, 5)
        addr({t: q * w for t, q in _play(ctx, done, by_pair, s1, s2).items()}, 6)
    if pairing:
        semis_boxes = []
        semi_ids = list((overrides or {}).get("_semis") or [])
        for i, pr in enumerate(pairing):
            dA, dB = reg_win[pr[0]], reg_win[pr[1]]
            row = find_row(None, 4, list(dA) + list(dB))
            if not row and i < len(semi_ids):  # still TBD: ESPN's bracket page said which game this is
                row = next((g for g in unmatched.get((None, 4), []) if g["game_id"] == semi_ids[i]), None)
            b = box(dA, dB, row, 4)
            b["labels"] = [f"{pr[0]} winner", f"{pr[1]} winner"]
            semis_boxes.append(b)
        s1 = _play(ctx, done, by_pair, reg_win[pairing[0][0]], reg_win[pairing[0][1]])
        s2 = _play(ctx, done, by_pair, reg_win[pairing[1][0]], reg_win[pairing[1][1]])
        fin = box(s1, s2, find_row(None, 5, list(s1) + list(s2)), 5)
        fin["labels"] = [f"{pairing[0][0]}/{pairing[0][1]} winner", f"{pairing[1][0]}/{pairing[1][1]} winner"]
    else:
        semis_boxes, pool = [], unmatched.get((None, 4), [])
        for i in range(2):
            row = pool[i] if i < len(pool) else None
            semis_boxes.append({"when": start_utc(row) if row else None, "tv": (row or {}).get("tv", ""),
                                "slots": [{"ids": []}, {"ids": []}], "labels": ["Region winner", "Region winner"]})
        row = (unmatched.get((None, 5)) or [None])[0]
        fin = {"when": start_utc(row) if row else None, "tv": (row or {}).get("tv", ""),
               "slots": [{"ids": []}, {"ids": []}], "labels": ["Semifinal winner", "Semifinal winner"]}
    views["Final Four"] = [{"name": "Final Four", "games": semis_boxes}, {"name": "Championship", "games": [fin]}]

    teams = sorted(reach)
    lost = {t for g in done.values() for t in ids_of(g) if winner(g) != t}
    alive = [t for t in teams if t not in lost]
    odds = [{"id": t, "seed": seed.get(t), "region": region.get(t), "r": [round(x * 100, 2) for x in reach[t]]}
            for t in alive]
    odds.sort(key=lambda o: (-o["r"][6], -o["r"][5], -o["r"][4], o["seed"] or 99))
    champ = next((winner(g) for g in done.values() if ncaa_round(g["note"]) == 5), None)
    # Columns still worth showing: a round drops off once every team left is sure to reach it
    show = [any(o["r"][i] < 99.95 for o in odds) for i in range(6)] + [True]
    return {"key": "ncaa", "name": "NCAA Tournament", "kind": "ncaa", "regions": regions,
            "pairing_known": bool(pairing), "views": views, "odds": odds, "cols": REACH_COLS, "show": show,
            "field": len(teams), "alive": len(alive), "champion": champ,
            "seeds": {t: seed.get(t) for t in teams}, "team_region": {t: region.get(t) for t in teams},
            "started": bool(done)}


# ---------------------------------------------------------------- NIT, Crown, CBI

def open_bracket(ctx, t, games):
    """A tournament without published seeds: games round by round, next-game chances, late title odds."""
    rows = [g for g in games if (tournament_of(g) or {}).get("key") == t["key"] and g.get("on_schedule", True)]
    if not rows:
        return None
    rounds = {}
    for g in rows:
        rounds.setdefault(open_round(g["note"]), []).append(g)
    order = sorted(rounds, key=lambda r: min(sort_key(g) for g in rounds[r]))
    done = {frozenset(ids_of(g)): g for g in rows if ctx.done(g) and len(ids_of(g)) == 2}
    lost = {x for g in done.values() for x in ids_of(g) if winner(g) != x}
    teams = sorted({x for g in rows for x in ids_of(g)})
    alive = [x for x in teams if x not in lost]

    # Line games up: each game's two feeder games sit next to each other in the round before
    ordered = {order[-1]: sorted(rounds[order[-1]], key=sort_key)}
    for i in range(len(order) - 1, 0, -1):
        prev = sorted(rounds[order[i - 1]], key=sort_key)
        placed = []
        for g in ordered[order[i]]:
            for x in ids_of(g):
                f = next((p for p in prev if x in ids_of(p) and p not in placed and ctx.done(p)), None)
                if f:
                    placed.append(f)
        ordered[order[i - 1]] = placed + [p for p in prev if p not in placed]

    cols = []
    for r in order:
        boxes = []
        for g in ordered[r]:
            ids = ids_of(g)
            b = {"when": start_utc(g), "tv": g.get("tv", ""), "slots": []}
            if len(ids) == 2 and ctx.done(g):
                b["final"] = True
                b["slots"] = [{"id": x, "score": score(g, x), "won": winner(g) == x} for x in (g["away_id"], g["home_id"])]
            else:
                sides = [g["away_id"], g["home_id"]]
                if len(ids) == 2:
                    p_home = ctx.p(g["home_id"], g["away_id"], 0 if g.get("neutral_site") else 1)
                    b["slots"] = [{"ids": [g["away_id"]], "p": round((1 - p_home) * 100, 1)},
                                  {"ids": [g["home_id"]], "p": round(p_home * 100, 1), "home": not g.get("neutral_site")}]
                    m = ctx.margin(g["home_id"], g["away_id"], 0 if g.get("neutral_site") else 1)
                    b["pick"] = {"side": 1 if m >= 0 else 0, "by": round(abs(m), 1)}
                else:
                    b["slots"] = [{"ids": [x] if real(x) else []} for x in sides]
            boxes.append(b)
        cols.append({"name": r, "games": boxes})

    # Next-game chance for each team still alive, and title odds once the last four are paired up
    nxt = {}
    for g in rows:
        ids = ids_of(g)
        if len(ids) == 2 and not ctx.done(g):
            p_home = ctx.p(g["home_id"], g["away_id"], 0 if g.get("neutral_site") else 1)
            nxt[g["home_id"]], nxt[g["away_id"]] = p_home, 1 - p_home
    title = None
    pending = [g for g in rows if len(ids_of(g)) == 2 and not ctx.done(g)]
    final_row = next((g for g in rounds[order[-1]]), None)
    site_final = 0 if not final_row or final_row.get("neutral_site") or not ids_of(final_row) else None
    if len(alive) == 1:
        title = {alive[0]: 1.0}
    elif len(alive) == 2 and len(pending) == 1:
        g = pending[0]
        title = {g["home_id"]: nxt[g["home_id"]], g["away_id"]: nxt[g["away_id"]]}
    elif len(alive) == 4 and len(pending) == 2 and {x for g in pending for x in ids_of(g)} == set(alive):
        a, b = pending
        title = {}
        for x, y in product(ids_of(a), ids_of(b)):
            q = nxt[x] * nxt[y]
            px = ctx.p(x, y, site_final or 0)
            title[x] = title.get(x, 0) + q * px
            title[y] = title.get(y, 0) + q * (1 - px)
    odds = [{"id": x, "next": round(nxt[x] * 100, 1) if x in nxt else None,
             "title": round(title.get(x, 0) * 100, 2) if title is not None else None} for x in alive]
    odds.sort(key=lambda o: (-(o["title"] or 0), -(o["next"] or 0)))
    champ = next((winner(g) for g in rows if g in rounds[order[-1]] and ctx.done(g) and len(ids_of(g)) == 2
                   and len(rounds[order[-1]]) == 1), None)
    return {"key": t["key"], "name": t["name"], "kind": "open", "views": {"Bracket": cols}, "odds": odds,
            "title_known": title is not None, "field": len(teams), "alive": len(alive), "champion": champ,
            "started": bool(done)}


def bracket_round_names(n):
    """Names for n rounds, e.g. 5 -> First Round, Second Round, Quarterfinals, Semifinals, Championship."""
    tail = ["Quarterfinals", "Semifinals", "Championship"][-n:] if n <= 3 else ["Quarterfinals", "Semifinals", "Championship"]
    head = ["First Round", "Second Round", "Third Round", "Fourth Round"][:max(0, n - 3)]
    return head + tail


def fixed_bracket(ctx, t, games, slots):
    """A tournament whose bracket was typed in the Overrides tab (see bracket_input.py).
    Same page as the round-by-round view, but every future game is placed, with exact odds to reach
    each round. Returns None if ESPN's games don't fit the bracket (then the round-by-round view shows)."""
    rows = [g for g in games if (tournament_of(g) or {}).get("key") == t["key"] and g.get("on_schedule", True)]
    if not rows or not slots:
        return None
    if {x for g in rows for x in ids_of(g)} - {s for s in slots if s}:
        return None  # ESPN lists a team the bracket doesn't have
    done = {frozenset(ids_of(g)): g for g in rows if ctx.done(g) and len(ids_of(g)) == 2}
    by_pair = {frozenset(ids_of(g)): g for g in rows if len(ids_of(g)) == 2}
    pool = sorted(rows, key=sort_key)
    used = set()

    def find_row(A, B):
        """The ESPN game for this bracket spot: both teams, or one known team and a TBD."""
        for g in pool:
            ids = ids_of(g)
            if g["game_id"] in used or not ids:
                continue
            if (len(ids) == 2 and ((ids[0] in A and ids[1] in B) or (ids[0] in B and ids[1] in A))) or \
                    (len(ids) == 1 and ids[0] in A + B and len(A if ids[0] in A else B) == 1):
                used.add(g["game_id"])
                return g
        return None

    R = len(slots).bit_length() - 1
    names = bracket_round_names(R)
    level = [{s: 1.0} if s else {} for s in slots]
    reach = {s: [0.0] * R for s in slots if s}
    cols = []
    for k in range(R):
        boxes, nxt = [], []
        for i in range(0, len(level), 2):
            dA, dB = level[i], level[i + 1]
            A = [x for x, q in dA.items() if q > 1e-9]
            B = [x for x, q in dB.items() if q > 1e-9]
            if not dA or not dB:  # a bye: the other side moves on
                d = dA or dB
                nxt.append(d)
                boxes.append({"bye": True, "when": None, "tv": "", "slots": [{"ids": sorted(d, key=lambda x: -d[x])}, {"ids": []}],
                              "labels": ["", "Bye"]})
                continue
            row = find_row(A, B)
            win = _play(ctx, done, by_pair, dA, dB)
            nxt.append(win)
            b = {"when": start_utc(row) if row else None, "tv": (row or {}).get("tv", ""), "slots": []}
            fin = done.get(frozenset((A[0], B[0]))) if len(A) == 1 and len(B) == 1 else None
            if fin:
                b["final"] = True
                b["slots"] = [{"id": x, "score": score(fin, x), "won": winner(fin) == x} for x in (A[0], B[0])]
            else:
                for ids in (A, B):
                    ids = sorted(ids, key=lambda x: -win.get(x, 0))
                    sl = {"ids": ids, "p": round(sum(win.get(x, 0) for x in ids) * 100, 1)}
                    if row and len(ids) == 1 and not row.get("neutral_site") and row.get("home_id") == ids[0]:
                        sl["home"] = True
                    b["slots"].append(sl)
                if len(A) == 1 and len(B) == 1:
                    m = ctx.margin(A[0], B[0], site_for(row, A[0]))
                    b["pick"] = {"side": 0 if m >= 0 else 1, "by": round(abs(m), 1)}
                else:
                    b["likely"] = [max(A, key=lambda x: dA[x]), max(B, key=lambda x: dB[x])]
            boxes.append(b)
        for d in nxt:
            for x, q in d.items():
                reach[x][k] += q
        cols.append({"name": names[k], "games": boxes})
        level = nxt
    if any(g["game_id"] not in used for g in done.values()):
        return None  # a finished game that doesn't fit the bracket: the typed bracket must be wrong

    lost = {x for g in done.values() for x in ids_of(g) if winner(g) != x}
    alive = [x for x in reach if x not in lost]
    nxt_game = {}
    for g in rows:
        ids = ids_of(g)
        if len(ids) == 2 and not ctx.done(g):
            p_home = ctx.p(g["home_id"], g["away_id"], 0 if g.get("neutral_site") else 1)
            nxt_game[g["home_id"]], nxt_game[g["away_id"]] = p_home, 1 - p_home
    odds = [{"id": x, "r": [round(q * 100, 2) for q in reach[x]],
             "next": round(nxt_game[x] * 100, 1) if x in nxt_game else None,
             "title": round(reach[x][-1] * 100, 2)} for x in alive]
    odds.sort(key=lambda o: [-v for v in reversed(o["r"])])
    show = [any(o["r"][i] < 99.95 for o in odds) for i in range(R - 1)] + [True]
    champ = alive[0] if len(alive) == 1 and done else None
    return {"key": t["key"], "name": t["name"], "kind": "fixed", "views": {"Bracket": cols}, "odds": odds,
            "cols": names[1:] + ["Champion"], "show": show, "title_known": True,
            "field": len(reach), "alive": len(alive), "champion": champ, "started": bool(done)}


def as_it_stood(games, as_of):
    """Copies of the postseason games as ESPN listed them at the end of as_of (for the preview):
    later games lose any team that still had to win a game after that day, and nothing after it is final."""
    post = [dict(g) for g in games if tournament_of(g)]
    for g in post:
        if g["date_local"] <= as_of:
            continue
        g["completed"] = False
        for side, blank in (("home", "-1"), ("away", "-2")):
            t = g[f"{side}_id"]
            if any(h["game_id"] != g["game_id"] and t in (h["home_id"], h["away_id"])
                   and as_of < h["date_local"] < g["date_local"] for h in post):
                g[f"{side}_id"], g[f"{side}_team"], g[f"{side}_seed"] = blank, "TBD", ""
    return post


def build(ctx, games, overrides=None):
    """Every postseason tournament ESPN lists for the season, in page order."""
    out = []
    n = ncaa(ctx, games, overrides)
    if n:
        out.append(n)
    for t in TOURNAMENTS[1:]:
        o = fixed_bracket(ctx, t, games, (overrides or {}).get("_bracket_" + t["key"])) or open_bracket(ctx, t, games)
        if o:
            out.append(o)
    return out
