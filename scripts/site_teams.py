"""Team pages and the prediction track record (used by build_site.py).

For each season shown on the site this writes:
  site/data/<sport>/<season>/teams/<team_id>.json   one file per Division I team
  site/data/<sport>/<season>/track.json             how the predictions have done
  site/data/<sport>/<season>/stat_ranks.json        current season only: all teams in national order for each
                                                    stat, for the team posts (team.html?id=..&post=1)

Team stats count Division I games only, like the ratings. Possessions use the same formula
as the ratings model: FGA - ORB + TO + 0.475 x FTA.
"""

import json
from datetime import date, timedelta

from hareball import conferences, postseason, storage

# Season stats: (key, label, section, offense is better when higher?, shade good/bad?)
STATS = [
    ("efg", "eFG%", "Four factors", True, True),
    ("to", "TO%", "Four factors", False, True),
    ("orb", "OR%", "Four factors", True, True),
    ("ftr", "FT rate", "Four factors", True, True),
    ("p2", "2P%", "Shooting", True, True),
    ("p3", "3P%", "Shooting", True, True),
    ("ft", "FT%", "Shooting", True, False),
    ("r3", "3P rate", "Shooting", True, False),
    ("ast", "Assist rate", "Style", True, False),
    ("blk", "Block %", "Style", False, True),
    ("stl", "Steal %", "Style", False, True),
]


def _f(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def _div(a, b):
    return a / b if b else None


def factors(o, d):
    """Stats for one side (o) given the other side's box (d). Values are percentages."""
    poss = o["fga"] - o["orb"] + o["tov"] + 0.475 * o["fta"]
    opp_poss = d["fga"] - d["orb"] + d["tov"] + 0.475 * d["fta"]
    two_a = o["fga"] - o["fg3a"]
    pct = lambda x: None if x is None else 100 * x  # noqa: E731
    return {
        "eff": _div(100 * o["pts"], poss),
        "efg": pct(_div(o["fgm"] + 0.5 * o["fg3m"], o["fga"])),
        "to": pct(_div(o["tov"], poss)),
        "orb": pct(_div(o["orb"], o["orb"] + d["drb"])),
        "ftr": pct(_div(o["fta"], o["fga"])),
        "p2": pct(_div(o["fgm"] - o["fg3m"], two_a)),
        "p3": pct(_div(o["fg3m"], o["fg3a"])),
        "ft": pct(_div(o["ftm"], o["fta"])),
        "r3": pct(_div(o["fg3a"], o["fga"])),
        "ast": pct(_div(o["ast"], o["fgm"])),
        "blk": pct(_div(d["blk"], two_a)),       # share of this side's 2-point tries that got blocked
        "stl": pct(_div(d["stl"], poss)),        # share of this side's trips that ended in a steal
        "poss": poss, "opp_poss": opp_poss,
    }


BOX_KEYS = ["pts", "fgm", "fga", "fg3m", "fg3a", "ftm", "fta", "orb", "drb", "ast", "stl", "blk", "tov"]


def load_box(key, season):
    """{game_id: {team_id: box}} from team_box.csv."""
    out = {}
    path = storage.sport_dir(key) / str(season) / "team_box.csv"
    if not path.exists():
        return out
    import csv
    with path.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out.setdefault(r["game_id"], {})[r["team_id"]] = {k: _f(r.get(k)) for k in BOX_KEYS}
    return out


def r1(x):
    return None if x is None else round(x, 1)


def season_stats(d1_games, box):
    """Season totals for every team over D-I vs D-I games: {team: {"o": stats, "d": stats}}."""
    tot = {}
    for g in d1_games:
        b = box.get(g["game_id"], {})
        h, a = g["home_id"], g["away_id"]
        if h not in b or a not in b:
            continue
        for t, o in ((h, a), (a, h)):
            s = tot.setdefault(t, {"o": {k: 0.0 for k in BOX_KEYS}, "d": {k: 0.0 for k in BOX_KEYS}})
            for k in BOX_KEYS:
                s["o"][k] += b[t][k]
                s["d"][k] += b[o][k]
    return {t: {"o": factors(s["o"], s["d"]), "d": factors(s["d"], s["o"]), "tot": s} for t, s in tot.items()}


def stat_ranks(stats):
    """National rank for each stat, offense and defense (1 = best)."""
    ranks = {t: {"o": {}, "d": {}} for t in stats}
    for key, _, _, high_good, _ in STATS:
        for side in ("o", "d"):
            good_high = high_good if side == "o" else not high_good
            vals = [(t, s[side][key]) for t, s in stats.items() if s[side][key] is not None]
            vals.sort(key=lambda x: -x[1] if good_high else x[1])
            for i, (t, _) in enumerate(vals):
                ranks[t][side][key] = i + 1
    return ranks


# Makes and attempts behind the shooting percentages (shown on the team posts)
SHOTS = {"p2": lambda b: (b["fgm"] - b["fg3m"], b["fga"] - b["fg3a"]), "p3": lambda b: (b["fg3m"], b["fg3a"]),
         "ft": lambda b: (b["ftm"], b["fta"])}


def stat_lists(stats, ranks, rk, teams, d1_games):
    """Every team in national order for each stat, with the D-I average (all teams' totals combined).

    Keys are <stat>_o / <stat>_d (the same stats and ranks as the team pages) plus tempo. Each row is
    [team id, value], with makes and attempts added for the shooting stats.
    """
    total = {k: sum(s["tot"]["o"][k] for s in stats.values()) for k in BOX_KEYS}
    avg = factors(total, total)
    lists = {}
    for key, *_ in STATS:
        for side in ("o", "d"):
            have = sorted((t for t in stats if key in ranks[t][side]), key=lambda t: ranks[t][side][key])
            rows = []
            for t in have:
                row = [t, r1(stats[t][side][key])]
                if key in SHOTS:
                    row += [int(x) for x in SHOTS[key](stats[t]["tot"][side])]
                rows.append(row)
            lists[f"{key}_{side}"] = {"avg": r1(avg[key]), "rows": rows}
    tempo = sorted((v for v in rk.values() if v.get("t") and v.get("trank")), key=lambda v: v["trank"])
    if tempo:
        lists["tempo"] = {"avg": r1(sum(v["t"] for v in tempo) / len(tempo)), "rows": [[v["id"], r1(v["t"])] for v in tempo]}
    color = lambda t, k: "#" + teams[t][k] if teams.get(t, {}).get(k) else None  # noqa: E731
    return {
        "through": max((g.get("date_local", "") for g in d1_games), default=""),
        "teams": {t: [v["team"], v["conf"], color(t, "color"), color(t, "alt_color")] for t, v in rk.items()},
        "stats": lists,
    }


def rank_history(key, season, publish_date):
    """{team: [[date, rank, adj_em], ...]} from the daily snapshots, from the publish date on."""
    import csv
    out = {}
    sdir = storage.sport_dir(key) / str(season) / "ratings_history"
    if not sdir.exists():
        return out
    for p in sorted(sdir.glob("*.csv")):
        if publish_date and p.stem < publish_date:
            continue
        with p.open(newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                try:
                    out.setdefault(r["team_id"], []).append([p.stem, int(r["rank"]), round(float(r["adj_em"]), 1)])
                except (KeyError, ValueError):
                    continue
    return out


def track_record(preds, publish_date):
    """How the predictions have done: live picks (made before tip-off) and recalculated ones, by week."""
    def blank():
        return {"games": 0, "correct": 0, "miss": 0.0}

    weeks, totals = {}, {"live": blank(), "recalculated": blank()}
    bins = [{"lo": lo, "hi": lo + 10, "games": 0, "wins": 0, "expected": 0.0} for lo in range(50, 100, 10)]
    for r in preds.values():
        if str(r.get("correct", "")) == "" or str(r.get("locked")).lower() != "true":
            continue
        if publish_date and r.get("date", "") < publish_date:
            continue
        src = r.get("source") or "live"
        if src not in totals:
            continue
        d = date.fromisoformat(r["date"])
        wk = (d - timedelta(days=d.weekday())).isoformat()
        ok = str(r["correct"]).lower() == "true"
        miss = abs(_f(r.get("margin_error")))
        for bucket in (totals[src], weeks.setdefault(wk, {"live": blank(), "recalculated": blank()})[src]):
            bucket["games"] += 1
            bucket["correct"] += ok
            bucket["miss"] += miss
        if src == "live":
            p = _f(r.get("fav_win_prob"))
            for b in bins:
                if b["lo"] <= 100 * p < b["hi"] or (b["hi"] == 100 and 100 * p >= 100):
                    b["games"] += 1
                    b["wins"] += ok
                    b["expected"] += p
                    break

    def done(b):
        return {"games": b["games"], "correct": b["correct"],
                "miss": round(b["miss"] / b["games"], 1) if b["games"] else None}

    return {
        "publish_date": publish_date,
        "totals": {k: done(v) for k, v in totals.items()},
        "weeks": [{"week": wk, "live": done(v["live"]), "recalculated": done(v["recalculated"])}
                  for wk, v in sorted(weeks.items(), reverse=True)],
        "confidence": [{"lo": b["lo"], "hi": b["hi"], "games": b["games"], "wins": b["wins"],
                        "expected": round(100 * b["expected"] / b["games"], 1) if b["games"] else None}
                       for b in bins],
    }


def build_teams(ctx, out_dir):
    """Write one JSON file per D-I team. ctx holds what build_site already loaded."""
    games, season, preds = ctx["games"], ctx["season"], ctx["preds"]
    rk = {t["id"]: t for t in ctx["rankings"]["teams"]}
    published = ctx["rankings"]["published"]
    box = load_box(ctx["key"], season)
    drop = ctx["drop_statuses"]
    meta = ctx["ratings_meta"]

    live = [g for g in games.values() if g.get("status") not in drop and g.get("on_schedule", True)]
    d1_done = [g for g in live if g.get("completed") and g.get("home_d1") and g.get("away_d1")]
    stats = season_stats(d1_done, box)
    sranks = stat_ranks(stats)
    if not ctx["rankings"]["final"]:
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "stat_ranks.json").write_text(
            json.dumps(stat_lists(stats, sranks, rk, ctx["teams"], d1_done), separators=(",", ":"), ensure_ascii=False),
            encoding="utf-8")
    history = rank_history(ctx["key"], season, ctx["rankings"]["publish_date"]) if published else {}

    # Per-game adjusted efficiencies (additive model): AdjO = OE - opponent AdjD + average - home edge
    adj_o = {t: v["o"] for t, v in rk.items() if v.get("o") is not None}
    adj_d = {t: v["d"] for t, v in rk.items() if v.get("d") is not None}
    avg = sum(adj_o.values()) / len(adj_o) if adj_o else 0
    tempos = [v["t"] for v in rk.values() if v.get("t")]
    tau = sum(tempos) / len(tempos) if tempos else 68
    h = (meta.get("home_court_points") or 0) * 100 / (2 * tau) if tau else 0  # per 100 possessions, each side

    by_team = {}
    for g in sorted(live, key=lambda g: (g.get("date_local", ""), g.get("time_local", ""))):
        for s, o in (("home", "away"), ("away", "home")):
            if g.get(f"{s}_d1"):
                by_team.setdefault(g[f"{s}_id"], []).append((g, s, o))

    n_teams = len(rk)
    written = 0
    for tid, rows in by_team.items():
        if tid not in rk:
            continue
        me = rk[tid]
        my_conf = ctx["season_confs"].get(tid)
        w = l = cw = cl = 0
        exp_w = exp_l = exp_cw = exp_cl = 0.0
        sched = []
        for g, s, o in rows:
            opp = g[f"{o}_id"]
            site = "N" if g.get("neutral_site") else ("H" if s == "home" else "A")
            same_conf = bool(my_conf) and g.get(f"{o}_conf_id") == my_conf and g.get("season_type") == "Regular" \
                and not str(g.get("note", "")).strip()
            p = preds.get(g["game_id"]) if published else None
            wp = None
            if p and str(p.get("home_win_prob", "")) != "":
                wp = _f(p["home_win_prob"]) if s == "home" else 1 - _f(p["home_win_prob"])
            row = {"id": g["game_id"], "d": g.get("date_local", ""), "site": site, "opp": opp,
                   "opp_name": g.get(f"{o}_team", ""), "opp_d1": bool(g.get(f"{o}_d1")),
                   "opp_rk": rk.get(opp, {}).get("rk") if g.get(f"{o}_d1") else None,
                   "conf": same_conf, "note": g.get("note", ""),
                   "tag": (postseason.tag(g, ctx["conf_label"]) or {}).get("t"),
                   "wp": None if wp is None else round(wp, 3)}
            if p and str(p.get("home_pred", "")) != "":
                mine, theirs = (p["home_pred"], p["away_pred"]) if s == "home" else (p["away_pred"], p["home_pred"])
                row["pred"] = [r1(_f(mine)), r1(_f(theirs))]
                row["recalc"] = p.get("source") == "recalculated"
            if g.get("completed") and str(g.get(f"{s}_score", "")) != "":
                ms, os_ = int(g[f"{s}_score"]), int(g[f"{o}_score"])
                won = ms > os_
                w += won
                l += not won
                if same_conf:
                    cw += won
                    cl += not won
                row.update({"res": "W" if won else "L", "score": [ms, os_], "ot": max(int(_f(g.get("periods"))) - 2, 0)})
                row["rec"] = f"{w}-{l}"
                b = box.get(g["game_id"], {})
                if g.get("home_d1") and g.get("away_d1") and tid in b and opp in b:
                    fo, fd = factors(b[tid], b[opp]), factors(b[opp], b[tid])
                    row["o"] = {k: r1(fo[k]) for k in ("eff", "efg", "to", "orb", "ftr")}
                    row["x"] = {k: r1(fd[k]) for k in ("eff", "efg", "to", "orb", "ftr")}
                    if published and opp in adj_d and fo["eff"] is not None:
                        edge = 0 if site == "N" else (h if site == "H" else -h)
                        row["ao"] = r1(fo["eff"] - adj_d[opp] + avg - edge)
                        row["ad"] = r1(fd["eff"] - adj_o[opp] + avg + edge)
            elif wp is not None:
                exp_w += wp
                exp_l += 1 - wp
                if same_conf:
                    exp_cw += wp
                    exp_cl += 1 - wp
            sched.append(row)

        st = stats.get(tid)
        out = {
            "season": season, "id": tid, "team": me["team"], "conf": me["conf"], "conf_id": my_conf,
            "published": published, "n": n_teams,
            "rating": {k: me.get(k) for k in ("rk", "em", "o", "d", "t", "orank", "drank", "trank", "w", "l", "prov")}
            if published else {"w": me.get("w"), "l": me.get("l")},
            "record": [w, l], "conf_record": [cw, cl],
            "schedule": sched,
        }
        if published and (exp_w or exp_l):
            out["projected"] = [round(w + exp_w), round(l + exp_l)]
            if cw + cl + exp_cw + exp_cl:
                out["projected_conf"] = [round(cw + exp_cw), round(cl + exp_cl)]
        if st:
            out["stats"] = [{"key": k, "label": lab, "section": sec, "shade": shade,
                             "o": r1(st["o"][k]), "or": sranks[tid]["o"].get(k),
                             "d": r1(st["d"][k]), "dr": sranks[tid]["d"].get(k)} for k, lab, sec, _, shade in STATS]
            out["stats_n"] = len(stats)
        if ctx.get("postseason", {}).get(tid):
            out["postseason"] = ctx["postseason"][tid]
        if history.get(tid):
            out["history"] = history[tid]
        cid = ctx.get("season_confs", {}).get(tid)
        outlook = (ctx.get("outlooks") or {}).get(cid)
        if outlook and tid in outlook["teams"]:
            out["outlook"] = dict(outlook["teams"][tid], sims=outlook["sims"], rounds_names=outlook.get("rounds", []),
                                  milestones=outlook.get("milestones", []),
                                  conf_name=ctx["conf_label"](cid), conf_slug=conferences.slug(cid))
        (out_dir / "teams").mkdir(parents=True, exist_ok=True)
        (out_dir / "teams" / f"{tid}.json").write_text(json.dumps(out, separators=(",", ":"), ensure_ascii=False),
                                                       encoding="utf-8")
        written += 1
    return written
