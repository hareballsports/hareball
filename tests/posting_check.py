"""Check the Posting page's data rules: Watch Score, upset labels, the once-a-morning Top Games lock,
Conferences to watch flags, and the conference tournament bracket / champion (2025-26 Big Ten and A-10).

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

from hareball import flags, formats, posting, storage  # noqa: E402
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
    for b in bad:
        print("FAIL:", b)
    print("OK" if not bad else f"{len(bad)} problem(s)")
    sys.exit(1 if bad else 0)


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


if __name__ == "__main__":
    main()
