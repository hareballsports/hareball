"""Conferences to watch (Posting page): what happened today in each conference.

The hourly data job (scripts/simulate_season.py) calls record() after the conference outlooks are
worked out. It keeps two small files per season:

  data/<sport>/<season>/watch_log.csv    day, conf_id, team_id, key, status
      The first day each clinch or elimination was seen (key = title_share, title_outright, seed1,
      bye<N> (top-N seed with a bye), tourney (makes the conference tournament)), plus key "bracket"
      the day every seed was locked. The very first run of a season saves what is already settled
      with an empty day, so old news never shows up as today's flag.
  data/<sport>/<season>/title_odds.csv   day, conf_id, team_id, share, outright
      Each team's chance to win at least a share of the regular-season title, or all of it, the latest run of each
      day (kept for the last KEEP_DAYS days). Today vs the day before = the Title Swing flag.

scripts/build_site.py turns these into the flag chips for today and the last DAYS_KEPT days (today_flags,
day_flags). Each item has an id ("k") that the Posting page uses for its Posted / Skip marks, which are
saved in the browser. Unmarked flags carry forward on the page for CARRY_DAYS days.
"""

import csv
from datetime import date, timedelta

from hareball import formats

SWING_POINTS = 20      # title odds move (percentage points since yesterday) that earns a Title Swing chip
KEEP_DAYS = 8          # days of title odds kept in title_odds.csv
DAYS_KEPT = 14         # past days of flags sent to the Posting page (step back with the arrows to see them)
CARRY_DAYS = 3         # days an unmarked flag (or Ticket Punched) carries forward on the Posting page (Taylor)

LOG_FIELDS = ["day", "conf_id", "team_id", "key", "status"]
ODDS_FIELDS = ["day", "conf_id", "team_id", "share", "outright"]

# Chip order inside a card (and for ordering the cards): biggest, rarest news first
CHIPS = ["champion", "title", "bracket", "locked", "knocked", "swing", "scenarios"]


def _read(path):
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _write(path, fields, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def milestones(fmt, n_teams):
    """[(key, N, words)] for the spots a team can clinch or lose, best first.
    words finishes "clinched ..." / "can no longer get ...", e.g. "a top-4 seed (bye to the quarterfinals)"."""
    out = [("seed1", 1, "the #1 seed")]
    if not fmt:
        return out
    entry = {s: formats.entry_round(fmt, s) for s in range(1, fmt["teams"] + 1)}
    tiers = {}
    for rnd in sorted({r for r in entry.values() if r}, reverse=True):
        n = max(s for s, r in entry.items() if r is not None and r >= rnd)
        tiers.setdefault(n, rnd)
    for n in sorted(tiers):
        if n > 1:
            skip = (f"skips the {fmt['round_names'][0].lower()}" if fmt["round_names"][0] == "Play-in" and tiers[n] == 1
                    else f"bye to the {fmt['round_names'][tiers[n]].lower()}")
            out.append((f"bye{n}", n, f"a top-{n} seed ({skip})"))
    if fmt["teams"] < n_teams:
        out.append(("tourney", fmt["teams"], "a spot in the conference tournament"))
    return out


def statuses(outlook, fmt):
    """{(team_id, key, status)} settled for certain in this outlook, plus ("", "bracket", "set")."""
    teams = outlook.get("teams") or {}
    out = set()
    for t, v in teams.items():
        lo, hi = v.get("possible") or [0, len(teams) - 1]
        title = (v.get("marks") or {}).get("title")
        if title in ("share", "outright"):
            out.add((t, "title_share", "in"))
        if title == "outright":
            out.add((t, "title_outright", "in"))
        if title == "eliminated":
            out.add((t, "title_share", "out"))
        for key, n, _ in milestones(fmt, len(teams)):
            if hi < n:
                out.add((t, key, "in"))
            elif lo >= n:
                out.add((t, key, "out"))
    if fmt and teams and all((v.get("possible") or [0, 1])[0] == (v.get("possible") or [0, 1])[1] for v in teams.values()):
        out.add(("", "bracket", "set"))
    return out


def record(sdir, day, outlooks, fmts):
    """Save today's new clinches/eliminations and title odds. outlooks: {conf_id: outlook dict}."""
    log_path, odds_path = sdir / "watch_log.csv", sdir / "title_odds.csv"
    first_run = not log_path.exists()
    log = _read(log_path)
    seen = {(r["conf_id"], r["team_id"], r["key"], r["status"]) for r in log}
    added = 0
    for conf, ol in sorted(outlooks.items()):
        for t, key, status in sorted(statuses(ol, fmts.get(conf))):
            if (conf, t, key, status) not in seen:
                log.append({"day": "" if first_run else day, "conf_id": conf, "team_id": t, "key": key, "status": status})
                seen.add((conf, t, key, status))
                added += 1
    if added or first_run:
        _write(log_path, LOG_FIELDS, log)

    # Title odds: today's rows replaced by the latest run, old days dropped
    cutoff = (date.fromisoformat(day) - timedelta(days=KEEP_DAYS)).isoformat()
    rows = [r for r in _read(odds_path) if r["day"] != day and r["day"] >= cutoff]
    for conf, ol in sorted(outlooks.items()):
        if not ol.get("games_left"):
            continue   # regular season over: no title race left
        for t, v in sorted((ol.get("teams") or {}).items()):
            rows.append({"day": day, "conf_id": conf, "team_id": t, "share": v["title"][0], "outright": v["title"][1]})
    rows.sort(key=lambda r: (r["day"], int(r["conf_id"]) if r["conf_id"].isdigit() else 0, r["team_id"]))
    _write(odds_path, ODDS_FIELDS, rows)
    return added


def title_id(conf, team, key):
    """The Posted / Skip id shared by a Title Clinched flag and its banner."""
    return f"p:{conf}:{key.replace('title_', 'title-')}:{team}"


def day_flags(sdir, day, conf, fmt, names, n_teams, log=None):
    """Chips saved in watch_log.csv for one conference and day: Title Clinched, Bracket Set, Locked In,
    Knocked Out.
    Returns {chip: [item, ...]}; each item is {"k": id for the Posted/Skip mark, "t": text, ...}."""
    chips = {}
    rows = [r for r in (log if log is not None else _read(sdir / "watch_log.csv")) if r["conf_id"] == conf and r["day"] == day]
    words = {k: w for k, _, w in milestones(fmt, n_teams or 99)}
    words.update({"title_share": "a share of the regular-season title", "title_outright": "the outright regular-season title"})
    if any(r["key"] == "bracket" for r in rows):
        chips["bracket"] = [{"k": f"f:{conf}:bracket", "t": f"All {fmt['teams'] if fmt else n_teams} seeds locked", "link": "bracket"}]
    # One line per team and direction: the biggest thing clinched, the biggest thing lost
    order_in = ["title_outright", "title_share", "seed1"] + [k for k, _, _ in milestones(fmt, 99) if k.startswith("bye")] + ["tourney"]
    order_out = ["tourney"] + [k for k, _, _ in reversed(milestones(fmt, 99)) if k.startswith("bye")] + ["seed1", "title_share"]
    by_team = {}
    for r in rows:
        if r["key"] != "bracket":
            by_team.setdefault((r["team_id"], r["status"]), set()).add(r["key"])
    for (t, status), keys in sorted(by_team.items(), key=lambda x: names.get(x[0][0], x[0][0])):
        order = order_in if status == "in" else order_out
        k = next((k for k in order if k in keys), None)
        if not k or k not in words:
            continue
        if k in ("title_outright", "title_share") and status == "in":
            # Same id as the title clinch banner, so marking either marks both
            chips.setdefault("title", []).append({"k": title_id(conf, t, k), "team": t, "dir": "title",
                                                  "t": f"{names.get(t, t)} clinched {words[k]}"})
            continue
        item = {"k": f"f:{conf}:{t}:{k}:{status}", "team": t, "dir": status, "rank": order.index(k)}
        if status == "in":
            chips.setdefault("locked", []).append(dict(item, t=f"{names.get(t, t)} clinched {words[k]}"))
        else:
            chips.setdefault("knocked", []).append(dict(item, t=f"{names.get(t, t)} can no longer get {words[k]}"))
    return chips


def today_flags(sdir, day, conf, outlook, fmt, names):
    """Today's chips for one conference: the saved ones plus Title Swing and Final Scenarios, which only
    make sense for today's numbers. (Champion Crowned comes from the games, in build_site.py.)"""
    n = len((outlook or {}).get("teams") or {})
    chips = day_flags(sdir, day, conf, fmt, names, n)
    # Title Swing: today's latest odds vs the day before
    odds = [r for r in _read(sdir / "title_odds.csv") if r["conf_id"] == conf]
    before = sorted({r["day"] for r in odds if r["day"] < day})
    if before and outlook and outlook.get("games_left"):
        prev = {r["team_id"]: float(r["share"]) for r in odds if r["day"] == before[-1]}
        swings = []
        for t, v in (outlook.get("teams") or {}).items():
            now, was = v["title"][0], prev.get(t)
            if was is not None and abs(now - was) >= SWING_POINTS:
                swings.append((-abs(now - was), {"k": f"f:{day}:{conf}:swing:{t}", "t": f"{names.get(t, t)} title odds {_pct(was)} → {_pct(now)}"}))
        if swings:
            chips["swing"] = [s for _, s in sorted(swings, key=lambda x: x[0])]
    if outlook and outlook.get("scenarios"):
        n_sc, k = len(outlook["scenarios"]), outlook.get("games_left") or 0
        # Same id as the Final Scenarios post, so marking either marks both; a new id after each game
        chips["scenarios"] = [{"k": f"p:{conf}:scenarios:{k}", "t": f"{k} game{'' if k == 1 else 's'} left · {n_sc:,} scenario{'' if n_sc == 1 else 's'}"}]
    return chips


def log_days(sdir, since):
    """Days (on or after since) that have saved flags, newest last."""
    return sorted({r["day"] for r in _read(sdir / "watch_log.csv") if r["day"] and r["day"] >= since})


def _pct(x):
    if 0 < x < 0.5:
        return "<1%"
    if 99.5 <= x < 100:
        return ">99%"
    return f"{round(x)}%"
