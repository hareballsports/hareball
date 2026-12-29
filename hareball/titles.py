"""Title clinch posts (Posting page): the banner for a team that clinched its regular-season title.

flags.py saves the day a team was first sure of a share (title_share) or the outright title
(title_outright) in watch_log.csv, and every team's title chances per day in title_odds.csv. This
module turns those into what the banners draw:
  - share: every team that can still get a share, with its record, games left and title chance (the
    chance to win it outright for a team that has a share locked up, the chance of a share for the rest)
  - outright: the champion's whole conference schedule, results so far and dates for what's left
Everything is as of the end of the day it was clinched, so a banner posted a day or two later still
matches its date. A share and the outright title clinched on the same day make one post: outright.
"""

from fractions import Fraction


def _pct(w, l):
    return Fraction(w, w + l) if w + l else Fraction(1, 2)


def _score(g):
    try:
        hs, as_ = int(float(g["home_score"])), int(float(g["away_score"]))
    except (KeyError, TypeError, ValueError):
        return None
    return (hs, as_) if g.get("completed") and hs != as_ else None


def records(conf_games, members, day, day_of):
    """{team: [wins, losses, games left]} in conference play at the end of `day`."""
    rec = {t: [0, 0, 0] for t in members}
    for g in conf_games:
        sc = _score(g) if day_of(g) <= day else None
        for t, us in ((g["home_id"], 0), (g["away_id"], 1)):
            if t in rec:
                rec[t][2 if sc is None else 0 if sc[us] > sc[1 - us] else 1] += 1
    return rec


def _best(r):
    return _pct(r[0] + r[2], r[1])


def _worst(r):
    return _pct(r[0], r[1] + r[2])


def clinched(rec, team, outright):
    """Is the title (or a share of it) certain, whatever happens in the games left?"""
    low = _worst(rec[team])
    return all(_best(r) < low if outright else _best(r) <= low for t, r in rec.items() if t != team)


def clinch_day(conf_games, members, team, outright, last_day, day_of):
    """The game day the title was clinched (on or before last_day)."""
    days = sorted({day_of(g) for g in conf_games if _score(g) and day_of(g) <= last_day})
    # Once clinched it stays clinched, so walk back from the latest day
    found = days[-1] if days else last_day
    for d in reversed(days):
        if not clinched(records(conf_games, members, d, day_of), team, outright):
            break
        found = d
    return found


def clinching_game(conf_games, members, team, outright, day, day_of):
    """The game that sealed it: the team's own win that day, or else the loss that ended the
    strongest rival's hopes of catching up."""
    before = records([dict(g, completed=False) if day_of(g) == day else g for g in conf_games], members, day, day_of)
    low = _worst(records(conf_games, members, day, day_of)[team])
    lost = []
    for g in conf_games:
        sc = _score(g) if day_of(g) == day else None
        if not sc:
            continue
        win, lose = (g["home_id"], g["away_id"]) if sc[0] > sc[1] else (g["away_id"], g["home_id"])
        if win == team:
            return g
        if lose != team and lose in before:
            top = _best(before[lose])
            if top >= low if outright else top > low:
                lost.append((top, g.get("time_local", ""), g))
    return max(lost, key=lambda x: x[0])[2] if lost else None


def posts(log, odds, conf, members, conf_games, all_games, name, ranks, today, since, day_of):
    """Title clinch posts for one conference, newest first.
    log / odds: rows of watch_log.csv / title_odds.csv; ranks(day): {team: Hareball rank} at the end of a day;
    day_of(game): its game day. Only clinches from `since` to `today`; a team's outright title replaces its share."""
    mine = [r for r in log if r["conf_id"] == conf and r["day"] <= today]
    seen = {}
    for r in mine:
        if r["status"] == "in" and r["key"] in ("title_share", "title_outright") and r["day"] and r["team_id"] in members:
            k = r["key"].split("_")[1]
            if seen.get(r["team_id"], ("",))[0] != "outright":
                seen[r["team_id"]] = (k, r["day"])
    out = []
    for team, (kind, flagged) in seen.items():
        if flagged < since:
            continue
        outright = kind == "outright"
        rec = records(conf_games, members, flagged, day_of)
        day = clinch_day(conf_games, members, team, outright, flagged, day_of)
        g = clinching_game(conf_games, members, team, outright, day, day_of)
        final = None
        if g:
            hs, as_ = _score(g)
            h, a = {"id": g["home_id"], "name": name(g["home_id"]), "s": hs}, {"id": g["away_id"], "name": name(g["away_id"]), "s": as_}
            final = {"w": h, "l": a} if hs > as_ else {"w": a, "l": h}
        w = l = 0
        for x in all_games:
            if team in (x["home_id"], x["away_id"]) and day_of(x) <= flagged and _score(x):
                hs, as_ = _score(x)
                won = (hs > as_) == (x["home_id"] == team)
                w, l = w + won, l + (not won)
        p = {"kind": kind, "id": team, "name": name(team), "flagged": flagged, "day": day, "final": final,
             "conf_rec": f"{rec[team][0]}-{rec[team][1]}", "rec": f"{w}-{l}", "left": rec[team][2],
             "rank": ranks(flagged).get(team)}
        if outright:
            p["road"] = []
            for x in sorted((x for x in conf_games if team in (x["home_id"], x["away_id"])),
                            key=lambda x: (day_of(x), x.get("game_id", ""))):
                home = x["home_id"] == team
                opp = x["away_id"] if home else x["home_id"]
                sc = _score(x) if day_of(x) <= flagged else None
                p["road"].append({"opp": opp, "name": name(opp), "at": "vs" if home or x.get("neutral_site") else "at",
                                  "day": day_of(x), "us": sc[0 if home else 1] if sc else None,
                                  "them": sc[1 if home else 0] if sc else None})
        else:
            def settled(status, last):
                return {r["team_id"] for r in mine if r["key"] == "title_share" and r["status"] == status and r["day"] <= last}
            locked, gone = settled("in", flagged) | {team}, settled("out", flagged)
            pct = {r["team_id"]: r for r in odds if r["conf_id"] == conf and r["day"] == flagged}
            shared = len(locked) > 1      # two teams sure of a share: nobody can win it outright
            race = []
            for t in members:
                if t in gone:
                    continue
                r = pct.get(t) or {}
                race.append({"id": t, "name": name(t), "rec": f"{rec[t][0]}-{rec[t][1]}", "left": rec[t][2],
                             "in": t in locked,
                             "pct": None if t in locked and shared else _num(r.get("outright" if t in locked else "share"))})
            race.sort(key=lambda x: (x["id"] != team, not x["in"], -(x["pct"] or 0), x["name"]))
            p["race"], p["shared"] = race, shared
        out.append(p)
    out.sort(key=lambda p: (p["flagged"], p["name"]), reverse=True)
    return out


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None
