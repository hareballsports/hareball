"""Check that the website's tiebreaker code (site/assets/standings.js) matches the Python code.

Builds thousands of random finishes, orders each one in Python and in JavaScript (needs Node),
and compares the order, the notes and the flagged ties. Run: python tests/standings_check.py
"""

import json
import random
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from hareball import config, formats, simulate, storage  # noqa: E402
from build_standings import load_conference_overrides, load_net_ranks  # noqa: E402

JS = r"""
const {Standings} = require(process.argv[2]);
const cases = JSON.parse(require('fs').readFileSync(process.argv[3], 'utf8'));
const out = cases.map(c => {
  const s = new Standings(c.state).withResults(c.results);
  const order = s.order();
  return {order, notes: order.map(t => s.notes[t]), unresolved: order.filter(t => s.unresolved.has(t))};
});
require('fs').writeFileSync(process.argv[4], JSON.stringify(out));
"""


def cases_for(key, sport, season, through, n, rng, p_mode, conf="7"):
    games = storage.load_games(key, season)
    rows = [g for g in games.values() if conf in (g["home_conf_id"], g["away_conf_id"])]
    overrides = load_conference_overrides(key)
    # Pretend the season stopped on `through`: later conference games become picks
    hidden = {}
    for gid, g in games.items():
        hidden[gid] = dict(g)
        if g.get("date_local", "") > through:
            hidden[gid]["completed"] = False
    inputs = simulate.conference_inputs(key, sport, season, hidden, conf, overrides=overrides)
    base = inputs["base"]
    members = sorted(base.members)
    out = []
    for i in range(n):
        # Some cases have a few NET ranks typed in, some have no ratings for one team
        net = {t: rng.randint(1, 120) for t in members} if i % 10 == 0 else {}
        if i % 10 == 1:
            net = {t: rng.randint(1, 120) for t in rng.sample(members, 6)}
        ratings = dict(base.ratings)
        if i % 13 == 0 and ratings:
            ratings.pop(rng.choice(members), None)
        if i % 7 == 0:  # equal ratings for everyone: falls back to names
            ratings = {t: 10.0 for t in members}
        results = []
        # Half the cases stop part-way through (like the real standings during the season)
        left = inputs["remaining"] if i % 2 else inputs["remaining"][:rng.randint(0, len(inputs["remaining"]))]
        for g in left:
            p = 0.5 if p_mode == "coin" else g["p_home"]
            pair = (g["home"], g["away"]) if rng.random() < p else (g["away"], g["home"])
            results.append(pair + (None if g["neutral"] else g["home"],))
        py = base.with_results([])
        py.net_ranks, py.ratings, py.restart_when_two_remain = net, ratings, (i % 5 == 0)
        if i % 3 == 2:  # same D-I record for everyone, so more ties reach the NET step
            py.d1 = {t: [10, 2] for t in members}
        state = simulate.engine_state(py)
        state["net"], state["ratings"] = net, ratings
        py = py.with_results(results)
        order = py.order()
        out.append({"state": state, "results": results,
                    "expect": {"order": order, "notes": [py.notes[t] for t in order],
                               "unresolved": [t for t in order if t in py.unresolved]}})
    return out


def handbook_examples():
    """The American handbook's own unequal-games examples (sections 3.8-3.9)."""
    from hareball.standings import ConferenceStandings
    adv = ConferenceStandings._advantage
    for a, b, want in [((2, 0), (0, 1), True), ((3, 0), (1, 1), True), ((1, 1), (0, 1), False),
                       ((2, 0), (1, 0), False), ((1, 0), (1, 1), False), ((0, 1), (0, 2), False),
                       ((3, 1), (1, 2), True), ((2, 1), (1, 1), False), ((1, 2), (0, 2), False),
                       ((2, 0), (2, 1), False), ((0, 2), (0, 3), False)]:
        assert adv(a, b) == want, f"American handbook example {a} vs {b} should be {want}"
    print("American handbook unequal-games examples: all match")


# The CAA's own 2026 seeding scenarios, written before the last six regular-season games
# (/mnt/project-files/conference-materials/caa-2026-scenarios.pdf): (record, teams tied at exactly
# that record, the order the CAA said they'd be seeded in)
CAA_2026_SCENARIOS = [
    ((14, 4), ["UNC Wilmington", "Charleston"], ["UNC Wilmington", "Charleston"]),
    ((11, 7), ["Hofstra", "Drexel"], ["Hofstra", "Drexel"]),
    ((11, 7), ["Hofstra", "Drexel", "Monmouth"], ["Hofstra", "Drexel", "Monmouth"]),
    ((10, 8), ["Drexel", "Monmouth"], ["Monmouth", "Drexel"]),
    ((10, 8), ["Drexel", "Monmouth", "Stony Brook", "William & Mary"],
     ["Monmouth", "Drexel", "William & Mary", "Stony Brook"]),
    ((10, 8), ["Drexel", "Monmouth", "William & Mary"], ["Monmouth", "Drexel", "William & Mary"]),
    ((10, 8), ["Drexel", "Monmouth", "Stony Brook"], ["Monmouth", "Drexel", "Stony Brook"]),
    ((10, 8), ["Drexel", "Stony Brook", "William & Mary"], ["Drexel", "William & Mary", "Stony Brook"]),
    ((10, 8), ["Monmouth", "Stony Brook", "William & Mary"], ["Monmouth", "William & Mary", "Stony Brook"]),
    ((10, 8), ["Drexel", "Stony Brook"], ["Stony Brook", "Drexel"]),
    ((10, 8), ["Monmouth", "Stony Brook"], ["Monmouth", "Stony Brook"]),
    ((10, 8), ["Drexel", "William & Mary"], ["Drexel", "William & Mary"]),
    ((10, 8), ["Monmouth", "William & Mary"], ["Monmouth", "William & Mary"]),
    ((10, 8), ["Stony Brook", "William & Mary"], ["William & Mary", "Stony Brook"]),
    ((9, 9), ["Towson", "Stony Brook", "William & Mary"], ["William & Mary", "Towson", "Stony Brook"]),
    ((9, 9), ["Towson", "Stony Brook"], ["Towson", "Stony Brook"]),
    ((8, 10), ["Campbell", "Hampton", "Towson"], ["Towson", "Campbell", "Hampton"]),
    ((8, 10), ["Campbell", "Towson"], ["Towson", "Campbell"]),
    ((8, 10), ["Hampton", "Towson"], ["Towson", "Hampton"]),
    ((7, 11), ["Campbell", "Elon", "Hampton"], ["Elon", "Campbell", "Hampton"]),
    ((8, 10), ["Campbell", "Hampton"], ["Campbell", "Hampton"]),
    ((7, 11), ["Campbell", "Hampton"], ["Campbell", "Hampton"]),
    ((7, 11), ["Elon", "Hampton"], ["Hampton", "Elon"]),
    ((7, 11), ["Campbell", "Elon"], ["Elon", "Campbell"]),
]


def caa_scenarios(key, sport):
    """Every way the CAA's last six 2026 games could have gone, checked against the CAA's own
    scenarios document. Returns the 64 cases so the website code is checked on them too."""
    import itertools
    games = storage.load_games(key, 2026)
    hidden = {gid: dict(g, completed=False) if g.get("date_local", "") > "2026-03-01" else g
              for gid, g in games.items()}
    inputs = simulate.conference_inputs(key, sport, 2026, hidden, "10",
                                        overrides=load_conference_overrides(key))
    base, left = inputs["base"], inputs["remaining"]
    assert len(left) == 6, f"expected the CAA's last 6 games, found {len(left)}"
    out, checked = [], 0
    for picks in itertools.product((0, 1), repeat=len(left)):
        results = [((g["home"], g["away"]) if p else (g["away"], g["home"])) + (None if g["neutral"] else g["home"],)
                   for g, p in zip(left, picks)]
        py = base.with_results(results)
        order = py.order()
        names = [py.names[t] for t in order]
        for rec, tied, want in CAA_2026_SCENARIOS:
            at = sorted(py.names[t] for t in py.members if (py.wins[t], py.losses[t]) == rec)
            if at != sorted(tied):
                continue
            got = [n for n in names if n in tied]
            assert got == want, f"CAA scenario {tied} at {rec}: got {got}, CAA says {want}"
            checked += 1
        out.append({"state": simulate.engine_state(base), "results": results,
                    "expect": {"order": order, "notes": [py.notes[t] for t in order],
                               "unresolved": [t for t in order if t in py.unresolved]}})
    assert checked, "no CAA scenario came up"
    print(f"CAA 2026 scenarios document: {checked} ties across 64 outcomes all match")
    return out


def reseed_checks(key, sport):
    """Reseeded brackets (the Horizon League): the path-by-path odds code gives the same answer as the
    fixed-bracket code on every fixed bracket, the 2026 Horizon games land where the reseeding says,
    and each round's odds add up to the number of teams in it."""
    from hareball import outlook
    rng = random.Random(11)
    ids = [str(i) for i in range(20)]
    p = {}
    for a in ids:
        for b in ids:
            if a < b:
                x = rng.random()
                p[(a, b)], p[(b, a)] = x, 1 - x
    for conf, fmts in formats.TOURNAMENT_FORMATS["mbb"].items():
        for fmt in fmts:
            if fmt.get("pools"):
                continue
            a = outlook._bracket_odds(fmt, ids[:fmt["teams"]], p, {})
            b = outlook._reseeded_odds(dict(fmt, pools={}), ids[:fmt["teams"]], p, {})
            assert all(abs(x - y) < 1e-9 for t in a for x, y in zip(a[t], b[t])), f"reseed odds differ for {conf}"
    fmt = formats.HORIZON_MBB_11
    odds = outlook._bracket_odds(fmt, ids[:11], p, {})
    per_round = [round(sum(v[k] for v in odds.values()), 9) for k in range(len(fmt["round_names"]) + 1)]
    assert per_round == [11, 10, 5, 4, 2, 1], f"Horizon round totals {per_round}"
    # The real 2026 Horizon tournament: each game's teams follow from the seeds and earlier winners
    games = storage.load_games(key, 2026)
    official = formats.OFFICIAL_SEEDS["mbb"]["45"][2026]
    name_id = {g[f"{s}_team"]: g[f"{s}_id"] for g in games.values() for s in ("home", "away")}
    seeds = [name_id[n] for n in official]
    seed_of = {t: i + 1 for i, t in enumerate(seeds)}
    played = {frozenset((g["home_id"], g["away_id"])): g for g in games.values()
              if "Horizon" in (g.get("note") or "") and g.get("completed")}
    winners = {}
    for gid, _, top, bottom in fmt["games"]:
        a, b = (formats.slot_team(fmt, x, seeds, winners, seed_of) for x in (top, bottom))
        g = played.get(frozenset((a, b)))
        assert g, f"Horizon 2026 {gid}: no game between seeds {seed_of.get(a)} and {seed_of.get(b)}"
        winners[gid] = g["home_id"] if int(g["home_score"]) > int(g["away_score"]) else g["away_id"]
    print("Reseeded brackets: matches the fixed-bracket odds everywhere; all 10 Horizon 2026 games in place")


def main():
    handbook_examples()
    reseed_checks("mbb", config.SPORTS["mbb"])
    rng = random.Random(7)
    key, sport = "mbb", config.SPORTS["mbb"]
    cases = []
    # Last season, stopped at different points; this season as it stands
    for through in ("2025-12-31", "2026-01-20", "2026-02-10", "2026-02-28", "2026-03-08"):
        cases += cases_for(key, sport, 2026, through, 600, rng, "coin")
        cases += cases_for(key, sport, 2026, through, 300, rng, "model")
    # Other conferences use the same engine (stand-in rules until their own are added)
    for conf in ("2", "12", "30", "46"):
        cases += cases_for(key, sport, 2026, "2026-02-20", 200, rng, "coin", conf)
    # ACC rules (restart after every split, no Division I step, coin-flip last resort)
    for through in ("2026-01-20", "2026-02-10", "2026-03-01"):
        cases += cases_for(key, sport, 2026, through, 400, rng, "coin", "2")
    # Big 12 rules (head-to-head restarts, road-record steps, two left = two-team steps)
    for through in ("2026-01-20", "2026-02-10", "2026-03-01"):
        cases += cases_for(key, sport, 2026, through, 400, rng, "coin", "8")
    # SEC rules (two left = two-team steps, walk the seeds one team at a time, drawing last)
    # and Big East rules (restart after every split, NET last)
    for through in ("2026-01-20", "2026-02-10", "2026-03-01"):
        cases += cases_for(key, sport, 2026, through, 400, rng, "coin", "23")
        cases += cases_for(key, sport, 2026, through, 400, rng, "coin", "4")
    # Atlantic 10 (restart after every split, coin toss / drawing last), Mountain West (head-to-head
    # restarts, NET last), WCC (walk the seeds one team at a time) and the American (unequal-games rules)
    for through in ("2026-01-20", "2026-02-10", "2026-03-01"):
        for conf in ("3", "44", "29", "62"):
            cases += cases_for(key, sport, 2026, through, 400, rng, "coin", conf)
    # Conference USA (seed walk), Missouri Valley (no walk, uneven pools), MAC, Sun Belt (one seed at a
    # time, head-to-head only when every pair met) and Big West (equal-games stops, road record)
    for through in ("2026-01-20", "2026-02-10", "2026-03-01"):
        for conf in ("11", "18", "14", "27", "9"):
            cases += cases_for(key, sport, 2026, through, 400, rng, "coin", conf)
    for conf in ("11", "18", "14", "27", "9"):
        cases += cases_for(key, sport, 2027, date.today().isoformat(), 300, rng, "coin", conf)
    # This season's new members and formats, including the Pac-12 (road record step, no road walk)
    for conf in ("21", "44", "29", "62", "3"):
        cases += cases_for(key, sport, 2027, date.today().isoformat(), 300, rng, "coin", conf)
    # SoCon (walk one team at a time, lower ties split by head-to-head first), CAA, Ivy, Southland,
    # Summit and Big Sky
    for through in ("2026-01-20", "2026-02-10", "2026-03-01"):
        for conf in ("24", "10", "12", "25", "49", "5"):
            cases += cases_for(key, sport, 2026, through, 300, rng, "coin", conf)
    for conf in ("24", "10", "12", "25", "49", "5"):
        cases += cases_for(key, sport, 2027, date.today().isoformat(), 300, rng, "coin", conf)
    cases += caa_scenarios(key, sport)
    # UAC (this season only), ASUN, Big South, OVC (coin toss last) and Patriot League (seed walk)
    for through in ("2026-01-20", "2026-02-10", "2026-03-01"):
        for conf in ("46", "6", "20", "22"):
            cases += cases_for(key, sport, 2026, through, 300, rng, "coin", conf)
    # Horizon League (two left go back to head-to-head; Detroit Mercy not eligible in 2026-27)
    for through in ("2026-01-20", "2026-02-10", "2026-03-01"):
        cases += cases_for(key, sport, 2026, through, 300, rng, "coin", "45")
    for conf in ("30", "46", "6", "20", "22", "45"):
        cases += cases_for(key, sport, 2027, date.today().isoformat(), 300, rng, "coin", conf)
    # NEC (New Haven not eligible in 2025-26), MAAC (coin toss last), America East, SWAC (one seed at a
    # time, point differential after head-to-head; Alabama A&M not eligible in 2026-27) and MEAC (Coppin
    # State not eligible in 2025-26)
    for through in ("2026-01-20", "2026-02-10", "2026-03-01", "2026-03-08"):
        for conf in ("19", "13", "1", "26", "16"):
            cases += cases_for(key, sport, 2026, through, 300, rng, "coin", conf)
    for conf in ("19", "13", "1", "26", "16"):
        cases += cases_for(key, sport, 2027, date.today().isoformat(), 300, rng, "coin", conf)
    # The real 2025-26 final standings must match each conference's official seeds
    for conf, by_season in formats.OFFICIAL_SEEDS["mbb"].items():
        official = by_season[2026]
        final = simulate.conference_inputs(key, sport, 2026, storage.load_games(key, 2026), conf,
                                           net_ranks=load_net_ranks(key, 2026),
                                           overrides=load_conference_overrides(key))["base"]
        cases.append({"state": simulate.engine_state(final), "results": [], "official": official, "conf": conf,
                      "expect": {"order": final.order(), "notes": [], "unresolved": []}})
        cases[-1]["expect"]["notes"] = [final.notes[t] for t in cases[-1]["expect"]["order"]]
        cases[-1]["expect"]["unresolved"] = [t for t in cases[-1]["expect"]["order"] if t in final.unresolved]
    cases += cases_for(key, sport, 2027, date.today().isoformat(), 1500, rng, "coin")
    cases += cases_for(key, sport, 2027, date.today().isoformat(), 500, rng, "model")
    with tempfile.TemporaryDirectory() as tmp:
        cpath, opath, jpath = Path(tmp, "cases.json"), Path(tmp, "out.json"), Path(tmp, "run.js")
        cpath.write_text(json.dumps([{"state": c["state"], "results": c["results"]} for c in cases]))
        jpath.write_text(JS)
        subprocess.run(["node", str(jpath), str(ROOT / "site/assets/standings.js"), str(cpath), str(opath)], check=True)
        got = json.loads(opath.read_text())
    seeds_ok = [o for o in cases if "official" in o]
    bad_seeds = []
    for o in seeds_ok:
        js = next(g for c, g in zip(cases, got) if c is o)
        names = [o["state"]["names"][t] for t in js["order"]]
        n = sum(a == b for a, b in zip(names, o["official"]))
        print(f"2025-26 {o['conf']} official seeds (website code): {n}/{len(o['official'])} match")
        if n != len(o["official"]):
            bad_seeds.append(o["conf"])
    bad = [i for i, (c, g) in enumerate(zip(cases, got)) if c["expect"] != g]
    ties = sum(1 for c in cases if any(c["expect"]["notes"]))
    flagged = sum(1 for c in cases if any("NET" in n for n in c["expect"]["notes"]))
    print(f"{len(cases)} seasons checked ({ties} with ties, {flagged} needing the NET step): "
          f"{len(cases) - len(bad)} match, {len(bad)} differ")
    for i in bad[:3]:
        print("Python:", cases[i]["expect"])
        print("JS:    ", got[i])
    sys.exit(1 if bad or bad_seeds else 0)


if __name__ == "__main__":
    main()
