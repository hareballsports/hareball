"""Check the Posting page's data rules: Watch Score, upset labels, the once-a-morning Top Games lock,
Conferences to watch flags, the conference tournament bracket / champion (2025-26 Big Ten and A-10), and
the title clinch banners (2025-26 clinches, from the real games), and the weekly posting schedule.

Uses a temporary copy of this season's folder, so nothing in data/ changes. Run: python tests/posting_check.py
"""

import shutil
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from hareball import conferences, config, flags, formats, outlook, post_schedule, posting, simulate, storage, titles  # noqa: E402
sys.path.insert(0, str(ROOT / "scripts"))
import build_site  # noqa: E402

TZ = ZoneInfo("America/Chicago")


def main():
    bad = []
    # Watch Score: two #1s in a coin flip = 100; worst teams in a blowout = 0
    if posting.watch_score(1, 1, 0.5, 365)[0] != 100:
        bad.append("watch score of #1 vs #1 coin flip should be 100")
    if posting.watch_score(365, 365, 1.0, 365)[0] != 0:
        bad.append("watch score of last vs last blowout should be 0")
    # Upset labels
    cases = [((0.30, 10, None), None), ((0.20, 10, None), "upset"), ((0.05, 10, None), "stunner"),
             ((0.20, 250, None), None), ((0.20, 250, 18), "upset"), ((0.25, 100, None), "upset")]
    for args, want in cases:
        if posting.upset_kind(*args) != want:
            bad.append(f"upset_kind{args} should be {want}")

    # Top Games lock: nothing before 5 AM, written once after, never rewritten
    season = max(int(p.name) for p in storage.sport_dir("mbb").iterdir() if p.name.isdigit())
    src = storage.sport_dir("mbb") / str(season)
    games = {g["game_id"]: g for g in storage.load_games("mbb", season).values()}
    with tempfile.TemporaryDirectory() as tmp:
        sdir = Path(tmp) / "s"
        sdir.mkdir()
        for sub in ("ratings_history", "predictions"):
            shutil.copytree(src / sub, sdir / sub)
        day = max(p.stem for p in (sdir / "ratings_history").glob("*.csv"))
        d = datetime.fromordinal(datetime.fromisoformat(day).toordinal() + 1).date()
        early = datetime(d.year, d.month, d.day, 4, 30, tzinfo=TZ)
        morning = early.replace(hour=6)
        later = early.replace(hour=11)
        if posting.lock_top_games(sdir, games, early, TZ):
            bad.append("Top Games locked before 5 AM")
        wrote = posting.lock_top_games(sdir, games, morning, TZ)
        f = sdir / "top_games" / f"{d.isoformat()}.csv"
        if wrote:
            rows = posting._read_csv(f)
            ws = [float(r["watch_score"]) for r in rows]
            if len(rows) > posting.TOP_GAMES or ws != sorted(ws, reverse=True):
                bad.append("Top Games list too long or not sorted by Watch Score")
            before = f.read_text()
            if posting.lock_top_games(sdir, games, later, TZ) or f.read_text() != before:
                bad.append("Top Games list changed after it was locked")
            print(f"{d}: locked {len(rows)} games, best Watch Score {ws[0] if ws else '-'}")
        else:
            print(f"{d}: no D-I games with predictions to lock (lock rules still checked)")

    bad += check_flags()
    bad += check_tourney()
    bad += check_titles()
    bad += check_schedule()
    bad += check_team_posts()
    for b in bad:
        print("FAIL:", b)
    print("OK" if not bad else f"{len(bad)} problem(s)")
    sys.exit(1 if bad else 0)


def check_team_posts():
    """Team posts: each stat's national list has every team once, in order, with the value the makes and attempts give,
    and every stat has its wording in team-post.js."""
    import site_teams
    bad = []
    box = lambda m, a: {**{k: 10.0 for k in site_teams.BOX_KEYS}, "fga": 60.0, "fgm": 25.0, "fg3m": m, "fg3a": a}  # noqa: E731
    d1 = [{"game_id": str(i), "home_id": h, "away_id": a, "date_local": f"2026-11-0{i}"}
          for i, (h, a) in enumerate([("1", "2"), ("2", "3"), ("3", "1")], 1)]
    boxes = {"1": {"1": box(9.0, 20.0), "2": box(5.0, 20.0)}, "2": {"2": box(6.0, 20.0), "3": box(8.0, 20.0)},
             "3": {"3": box(8.0, 20.0), "1": box(9.0, 20.0)}}
    st = site_teams.season_stats(d1, boxes)
    rk = {t: {"id": t, "team": "T" + t, "conf": "C", "t": 70.0 - int(t), "trank": int(t)} for t in "123"}
    out = site_teams.stat_lists(st, site_teams.stat_ranks(st), rk, {"1": {"color": "112233"}}, d1)
    if out["stats"]["p3_o"] != {"avg": 37.5, "rows": [["1", 45.0, 18, 40], ["3", 40.0, 16, 40], ["2", 27.5, 11, 40]]}:
        bad.append(f"3P% list is wrong: {out['stats']['p3_o']}")
    allowed = [r[1] for r in out["stats"]["p3_d"]["rows"]]
    if allowed != [32.5, 37.5, 42.5]:   # defense: the lowest allowed is first
        bad.append(f"3P% defense should run from lowest to highest: {allowed}")
    if out["through"] != "2026-11-03" or out["teams"]["1"] != ["T1", "C", "#112233", None]:
        bad.append("team posts: wrong date or team details")
    js = (ROOT / "site" / "assets" / "team-post.js").read_text(encoding="utf-8")
    bad += [f"team-post.js has no wording for {k}" for k in out["stats"] if f"    {k}: {{chip:" not in js]
    print(f"team posts: {len(out['stats'])} national lists in order, all with wording")
    return bad


def check_schedule():
    """Mid-Major Monday: the right six, saved once on Monday and never changed; every high major has one day."""
    bad = []
    days = [c for ids in post_schedule.HIGH_MAJOR_DAYS["mbb"].values() for c in ids]
    if sorted(days) != sorted(config.SPORTS["mbb"]["high_major"]):
        bad.append(f"every high major should have exactly one posting day, got {days}")

    def ol(fav, left=50, scenarios=None):
        return {"games_left": left, "scenarios": scenarios, "teams": {"a": {"title": [fav, 1]}, "b": {"title": [5, 1]}}}
    # Strongest first: Big Ten (high major), Pac-12 (provisional rules, still counts), then mid-majors. The MVC is in Final Scenarios
    # and the MAC's regular season is over, so both are skipped. The Ivy has the closest race outside the five.
    order = ["7", "21", "3", "44", "18", "29", "62", "14", "11", "27", "12", "49"]
    ols = {c: ol(60) for c in order}
    ols.update({"3": ol(20), "7": ol(10), "18": ol(10, 8, [{}]), "14": ol(10, 0), "12": ol(41), "49": ol(45)})
    with tempfile.TemporaryDirectory() as tmp:
        sdir = Path(tmp)

        def ratings(o):
            (sdir / "ratings.csv").write_text("conf_id,adj_em\n" + "".join(f"{c},{50 - i}\n" for i, c in enumerate(o)))
        saved = lambda: [(r["day"], r["conf_id"], r["why"]) for r in posting._read_csv(sdir / "mid_major_monday.csv")]
        ratings(order)
        monday = datetime(2027, 1, 4).date()
        if post_schedule.lock_monday(sdir, "mbb", datetime(2027, 1, 3).date(), ols, "") or saved():
            bad.append("Mid-Major Monday should only be saved on a Monday")
        post_schedule.lock_monday(sdir, "mbb", monday, ols, "")
        want = [("2027-01-04", c, w) for c, w in (("21", "rank"), ("3", "rank"), ("44", "rank"), ("29", "rank"),
                                                 ("62", "rank"), ("12", "race"))]
        if saved() != want:
            bad.append(f"Mid-Major Monday picks wrong: {saved()}")
        ratings(order[::-1])
        if post_schedule.lock_monday(sdir, "mbb", monday, ols, "") or saved() != want:
            bad.append("Mid-Major Monday changed after it was saved")
        post_schedule.lock_monday(sdir, "mbb", datetime(2027, 1, 11).date(), ols, "")
        if saved()[:6] != want or len(saved()) != 12:
            bad.append("a new Monday should add its own six and keep the old ones")
    print("weekly schedule: one day per high major; Mid-Major Monday picks saved once a week")
    return bad


def check_flags():
    """Clinches/eliminations show up once, on the day they happen; old news never does."""
    bad = []
    fmt = formats.tournament_format("mbb", "7", 2026)
    teams = {str(i): {"possible": [0, 17], "title": [10.0, 5.0], "marks": {}} for i in range(18)}
    day1 = {"7": {"teams": teams, "games_left": 20}}
    with tempfile.TemporaryDirectory() as tmp:
        sdir = Path(tmp)
        teams["0"]["marks"] = {"title": "share"}
        flags.record(sdir, "2026-02-01", day1, {"7": fmt})          # first run: baseline only
        if flags.today_flags(sdir, "2026-02-01", "7", day1["7"], fmt, {}).get("locked"):
            bad.append("first run of a season should not flag old clinches")
        teams["1"]["possible"] = [0, 3]                               # clinched a top-4 seed
        teams["2"]["possible"] = [16, 17]                             # out of the top 14 (and so the rest)
        teams["3"]["title"] = [40.0, 20.0]                            # title odds +30 since yesterday
        flags.record(sdir, "2026-02-02", day1, {"7": fmt})
        f = {k: [it["t"] for it in v] for k, v in flags.today_flags(sdir, "2026-02-02", "7", day1["7"], fmt, {"1": "A", "2": "B", "3": "C"}).items()}
        if f.get("locked") != ["A clinched a top-4 seed (bye to the quarterfinals)"]:
            bad.append(f"locked in chip wrong: {f.get('locked')}")
        if f.get("knocked") != ["B can no longer get a top-14 seed (bye to the second round)"]:
            bad.append(f"knocked out chip wrong: {f.get('knocked')}")
        if f.get("swing") != ["C title odds 10% → 40%"]:
            bad.append(f"title swing chip wrong: {f.get('swing')}")
        flags.record(sdir, "2026-02-03", day1, {"7": fmt})
        if flags.today_flags(sdir, "2026-02-03", "7", day1["7"], fmt, {}).get("locked"):
            bad.append("a clinch should only be flagged on the day it happened")
        for t in teams.values():
            t["possible"] = [int(next(k for k in teams if teams[k] is t))] * 2
        flags.record(sdir, "2026-03-08", day1, {"7": fmt})
        if [it["t"] for it in flags.today_flags(sdir, "2026-03-08", "7", day1["7"], fmt, {}).get("bracket", [])] != ["All 18 seeds locked"]:
            bad.append("Bracket Set chip missing once every seed is locked")
        # Past days keep their own flags (the page carries unmarked ones forward for flags.CARRY_DAYS days)
        past = flags.day_flags(sdir, "2026-02-02", "7", fmt, {"1": "A"}, 18)
        if [it["k"] for it in past.get("locked", [])] != ["f:7:1:bye4:in"]:
            bad.append(f"past day's flags not kept with their ids: {past}")
    return bad


def check_tourney():
    """2025-26 conference tournaments: the bracket follows the real games and the champion's road is right."""
    bad = []
    key, season = "mbb", 2026
    games = storage.load_games(key, season)
    teams = storage.load_teams(key)
    preds = build_site.load_predictions(key, season)
    sdir = storage.sport_dir(key) / str(season)
    ranks = {r["team_id"]: int(r["rank"]) for r in build_site.read_csv(sdir / "ratings.csv")}
    want = {"7": ("Purdue", 7, ["Northwestern", "Nebraska", "UCLA", "Michigan"]),
            "3": ("VCU", 2, ["Duquesne", "Saint Joseph's", "Dayton"])}
    for conf, (name, seed, road) in want.items():
        st = build_site.read_csv(sdir / f"standings_conf{conf}.csv")
        ol = {"teams": {r["team_id"]: {"possible": [int(r["position"]) - 1] * 2} for r in st}}
        tp = build_site.tourney_post(season, games, preds, teams, conf, st, formats.tournament_format(key, conf, season),
                                     ranks, ol, "2026-03-15")
        ch = (tp or {}).get("champ") or {}
        if (ch.get("name"), ch.get("seed")) != (name, seed) or [p["opp"]["name"] for p in ch.get("path", [])] != road:
            bad.append(f"conf {conf}: champion/road wrong: {ch.get('name')} {ch.get('seed')} {[p['opp']['name'] for p in ch.get('path', [])]}")
        elif not all(g["final"] and g["t"] and g["b"] for g in tp["games"]):
            bad.append(f"conf {conf}: every bracket game should be final")
        else:
            print(f"conf {conf}: {name} (No. {seed} seed) won {len(road)} games, {ch['rec']}")
    # This batch's brackets follow the real 2026 games, reseeded ones too (NEC, America East), and the
    # Ticket Punched post goes to the NCAA bid-taker when the champion can't go (Division I transition)
    names = {t: v.get("team") for t, v in teams.items()}
    ids = {v: k for k, v in names.items()}
    for conf, champ, runner, semi_losers in (("19", "Long Island University", "Mercyhurst", {"Wagner", "Stonehill"}),
                                             ("1", "UMBC", "Vermont", None), ("13", "Siena", "Merrimack", None),
                                             ("26", "Prairie View A&M", "Southern", None),
                                             ("16", "Howard", "North Carolina Central", None)):
        st = build_site.read_csv(sdir / f"standings_conf{conf}.csv")
        ol = {"teams": {r["team_id"]: {"possible": [int(r["position"]) - 1] * 2} for r in st}}
        fmt = formats.tournament_format(key, conf, season)
        run = lambda no, rule="runner_up": build_site.tourney_post(season, games, preds, teams, conf, st, fmt, ranks, ol,
                                                                  "2026-03-15", no_ncaa=no, bid_rule=rule)
        tp = run(set())
        tk = (tp or {}).get("ticket") or {}
        if not tp or not all(g["final"] and g["t"] and g["b"] for g in tp["games"]):
            bad.append(f"conf {conf}: every 2026 bracket game should be found and final")
        elif (tp["champ"] or {}).get("name") != champ or tk.get("how") != "champion":
            bad.append(f"conf {conf}: champion should be {champ}, got {(tp['champ'] or {}).get('name')}")
        else:
            tk2 = run({ids[champ]}).get("ticket") or {}
            if (tk2.get("name"), tk2.get("how")) != (runner, "runner_up") or tk2["path"][-1]["us"] >= tk2["path"][-1]["them"]:
                bad.append(f"conf {conf}: with {champ} NCAA-ineligible the ticket should go to {runner}, got {tk2.get('name')}")
            elif semi_losers and run({ids[champ], ids[runner]}, "nec").get("ticket") is not None:
                bad.append(f"conf {conf}: with both finalists ineligible the ticket should wait for the extra game")
            else:
                print(f"conf {conf}: bracket follows the 2026 games; {champ} champion; ticket to {runner} if {champ} can't go")
    return bad


def check_titles():
    """2025-26 title clinches: right day, right clinching game, right teams still in the race."""
    bad = []
    key, season, conf = "mbb", 2026, "7"
    games = storage.load_games(key, season)
    names = {t: v.get("team") for t, v in storage.load_teams(key).items()}
    day_of = build_site.game_day
    sdir = storage.sport_dir(key) / str(season)

    def conf_games(cid):
        members = {r["team_id"] for r in build_site.read_csv(sdir / f"standings_conf{cid}.csv")}
        return members, [g for g in games.values() if g.get("status") not in build_site.DROP_STATUSES
                         and titles_conf_game(g, members)]

    # The whole path for the Big Ten: outlook -> saved flags and odds -> banner
    fmt = formats.tournament_format(key, conf, season)
    members, cg = conf_games(conf)
    with tempfile.TemporaryDirectory() as tmp:
        tdir = Path(tmp)

        def banner(today):
            log, odds = build_site.read_csv(tdir / "watch_log.csv"), build_site.read_csv(tdir / "title_odds.csv")
            return titles.posts(log, odds, conf, members, cg, games.values(), lambda t: names.get(t, t),
                                lambda d: {}, today, "2026-02-20", day_of)
        for day in ("2026-02-22", "2026-02-24", "2026-02-27"):
            inputs = simulate.conference_inputs(key, config.SPORTS[key], season, games, conf, as_of=day)
            ol = outlook.analyze(inputs, n_sims=1000)
            flags.record(tdir, day, {conf: ol}, {conf: fmt})
            chips = flags.day_flags(tdir, day, conf, fmt, names, 18)
            got = [(it["t"], it["k"]) for it in chips.get("title", [])]
            want = {"2026-02-24": [("Michigan clinched a share of the regular-season title", "p:7:title-share:130")],
                    "2026-02-27": [("Michigan clinched the outright regular-season title", "p:7:title-outright:130")]}.get(day, [])
            if got != want:
                bad.append(f"Big Ten {day}: Title Clinched flag should be {want}, got {got}")
            if any("title" in it["t"] for it in chips.get("locked", [])):
                bad.append(f"Big Ten {day}: a title clinch should not also be in Locked In")
            b = banner(day)
            if day == "2026-02-24":
                p = b[0] if b else {}
                if [p.get(k) for k in ("kind", "day", "conf_rec", "rec", "left", "shared")] != ["share", day, "16-1", "26-2", 3, False] \
                        or {r["name"] for r in p["race"]} != {"Michigan", "Illinois", "Nebraska", "Michigan State", "Purdue"} \
                        or p["race"][0]["name"] != "Michigan" or not 90 < p["race"][0]["pct"] < 100 \
                        or any(r["pct"] > 10 for r in p["race"][1:]):
                    bad.append(f"Big Ten share banner wrong: {p}")
            if day == "2026-02-27":
                p = b[0] if b else {}
                if [p.get(k) for k in ("kind", "day", "conf_rec", "rec", "left")] != ["outright", day, "17-1", "27-2", 2] or len(b) != 1 \
                        or len(p["road"]) != 20 or [r["name"] for r in p["road"] if r["us"] is None] != ["Iowa", "Michigan State"]:
                    bad.append(f"Big Ten outright banner wrong: {p}")

    # Other conferences: (team, kind) -> day clinched and the game that did it
    want = {("18", "Belmont", "share"): ("2026-02-18", None), ("4", "St. John's", "share"): ("2026-03-06", "St. John's"),
            ("4", "St. John's", "outright"): ("2026-03-07", None), ("8", "Arizona", "outright"): ("2026-03-02", "Arizona"),
            ("24", "East Tennessee State", "outright"): ("2026-02-21", "East Tennessee State"),
            ("29", "Saint Mary's", "share"): ("2026-02-28", "Saint Mary's"), ("3", "VCU", "share"): ("2026-03-07", None)}
    found = 0
    ids = {v: k for k, v in names.items()}
    for (cid, team, kind), (day, winner) in want.items():
        members, cg = conf_games(cid)
        t = ids[team]
        d = titles.clinch_day(cg, members, t, kind == "outright", "2026-04-10", day_of)
        g = titles.clinching_game(cg, members, t, kind == "outright", d, day_of)
        won = names[g["home_id"] if int(g["home_score"]) > int(g["away_score"]) else g["away_id"]] if g else None
        if d != day or not g or (winner and won != winner) or (not winner and won == team):
            bad.append(f"{conferences.name(cid, season)} {team} {kind}: expected {day} {winner or 'a rival losing'}, got {d} {won}")
        else:
            found += 1
    print(f"title clinches: Big Ten flags and banners checked; {found} of {len(want)} other 2025-26 clinches on the right day")
    return bad


def titles_conf_game(g, members):
    return build_site.is_conference_game(g, members, build_site.load_conference_overrides("mbb"))


if __name__ == "__main__":
    main()
