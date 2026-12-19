"""Conference tournament formats and known results used to check our work.

A format applies from its `first_season` onward until a newer format replaces it.
If the conference changes its bracket, add a new entry here instead of editing the old one.
Seasons are named by the year they end (2026 = 2025-26).
"""

# Big Ten men's basketball, 18-team bracket (first used 2025-26, from the official 2026 bracket)
# Each game: (game id, round number, top slot, bottom slot)
# A slot is ("seed", n) or ("winner", game id).
BIG_TEN_MBB_18 = {
    "first_season": 2026,
    "teams": 18,
    "round_names": ["First round", "Second round", "Third round", "Quarterfinals", "Semifinals", "Championship"],
    "games": [
        ("G1", 0, ("seed", 17), ("seed", 16)),
        ("G2", 0, ("seed", 18), ("seed", 15)),
        ("G3", 1, ("seed", 9), ("winner", "G1")),
        ("G4", 1, ("seed", 13), ("seed", 12)),
        ("G5", 1, ("seed", 10), ("winner", "G2")),
        ("G6", 1, ("seed", 14), ("seed", 11)),
        ("G7", 2, ("winner", "G3"), ("seed", 8)),
        ("G8", 2, ("winner", "G4"), ("seed", 5)),
        ("G9", 2, ("winner", "G5"), ("seed", 7)),
        ("G10", 2, ("winner", "G6"), ("seed", 6)),
        ("G11", 3, ("seed", 1), ("winner", "G7")),
        ("G12", 3, ("winner", "G8"), ("seed", 4)),
        ("G13", 3, ("winner", "G9"), ("seed", 2)),
        ("G14", 3, ("winner", "G10"), ("seed", 3)),
        ("G15", 4, ("winner", "G11"), ("winner", "G12")),
        ("G16", 4, ("winner", "G13"), ("winner", "G14")),
        ("Final", 5, ("winner", "G15"), ("winner", "G16")),
    ],
}

# ACC men's basketball, 15-team bracket (seeds 16-18 don't qualify). From the official 2027 bracket
# (Taylor, Dec. 2026); 2025-26 used the same layout (its real games match it), so it starts in 2026.
ACC_MBB_15 = {
    "first_season": 2026,
    "teams": 15,
    "round_names": ["First round", "Second round", "Quarterfinals", "Semifinals", "Championship"],
    "games": [
        ("G1", 0, ("seed", 12), ("seed", 13)),
        ("G2", 0, ("seed", 10), ("seed", 15)),
        ("G3", 0, ("seed", 11), ("seed", 14)),
        ("G4", 1, ("seed", 8), ("seed", 9)),
        ("G5", 1, ("winner", "G1"), ("seed", 5)),
        ("G6", 1, ("winner", "G2"), ("seed", 7)),
        ("G7", 1, ("winner", "G3"), ("seed", 6)),
        ("G8", 2, ("seed", 1), ("winner", "G4")),
        ("G9", 2, ("seed", 4), ("winner", "G5")),
        ("G10", 2, ("seed", 2), ("winner", "G6")),
        ("G11", 2, ("seed", 3), ("winner", "G7")),
        ("G12", 3, ("winner", "G8"), ("winner", "G9")),
        ("G13", 3, ("winner", "G10"), ("winner", "G11")),
        ("Final", 4, ("winner", "G12"), ("winner", "G13")),
    ],
}

# Big 12 men's basketball, 16-team bracket. From the official 2026 bracket (Taylor, Dec. 2026).
BIG_12_MBB_16 = {
    "first_season": 2026,
    "teams": 16,
    "round_names": ["First round", "Second round", "Quarterfinals", "Semifinals", "Championship"],
    "games": [
        ("G1", 0, ("seed", 13), ("seed", 12)),
        ("G2", 0, ("seed", 16), ("seed", 9)),
        ("G3", 0, ("seed", 15), ("seed", 10)),
        ("G4", 0, ("seed", 14), ("seed", 11)),
        ("G5", 1, ("winner", "G1"), ("seed", 5)),
        ("G6", 1, ("winner", "G2"), ("seed", 8)),
        ("G7", 1, ("winner", "G3"), ("seed", 7)),
        ("G8", 1, ("winner", "G4"), ("seed", 6)),
        ("G9", 2, ("winner", "G5"), ("seed", 4)),
        ("G10", 2, ("winner", "G6"), ("seed", 1)),
        ("G11", 2, ("winner", "G7"), ("seed", 2)),
        ("G12", 2, ("winner", "G8"), ("seed", 3)),
        ("G13", 3, ("winner", "G9"), ("winner", "G10")),
        ("G14", 3, ("winner", "G11"), ("winner", "G12")),
        ("Final", 4, ("winner", "G13"), ("winner", "G14")),
    ],
}

# SEC: 16 teams, all play (2024-25 bracket from secsports.com; the real 2026 games matched it)
SEC_MBB_16 = {
    "first_season": 2026,
    "teams": 16,
    "round_names": ["First round", "Second round", "Quarterfinals", "Semifinals", "Championship"],
    "games": [
        ("G1", 0, ("seed", 16), ("seed", 9)),
        ("G2", 0, ("seed", 13), ("seed", 12)),
        ("G3", 0, ("seed", 15), ("seed", 10)),
        ("G4", 0, ("seed", 14), ("seed", 11)),
        ("G5", 1, ("winner", "G1"), ("seed", 8)),
        ("G6", 1, ("winner", "G2"), ("seed", 5)),
        ("G7", 1, ("winner", "G3"), ("seed", 7)),
        ("G8", 1, ("winner", "G4"), ("seed", 6)),
        ("G9", 2, ("winner", "G5"), ("seed", 1)),
        ("G10", 2, ("winner", "G6"), ("seed", 4)),
        ("G11", 2, ("winner", "G7"), ("seed", 2)),
        ("G12", 2, ("winner", "G8"), ("seed", 3)),
        ("G13", 3, ("winner", "G9"), ("winner", "G10")),
        ("G14", 3, ("winner", "G11"), ("winner", "G12")),
        ("Final", 4, ("winner", "G13"), ("winner", "G14")),
    ],
}

# Big East: 11 teams, seeds 1-5 skip the first round (matches the real 2026 games at Madison Square Garden)
BIG_EAST_MBB_11 = {
    "first_season": 2026,
    "teams": 11,
    "round_names": ["First round", "Quarterfinals", "Semifinals", "Championship"],
    "games": [
        ("G1", 0, ("seed", 8), ("seed", 9)),
        ("G2", 0, ("seed", 7), ("seed", 10)),
        ("G3", 0, ("seed", 6), ("seed", 11)),
        ("G4", 1, ("seed", 1), ("winner", "G1")),
        ("G5", 1, ("seed", 4), ("seed", 5)),
        ("G6", 1, ("seed", 2), ("winner", "G2")),
        ("G7", 1, ("seed", 3), ("winner", "G3")),
        ("G8", 2, ("winner", "G4"), ("winner", "G5")),
        ("G9", 2, ("winner", "G6"), ("winner", "G7")),
        ("Final", 3, ("winner", "G8"), ("winner", "G9")),
    ],
}

TOURNAMENT_FORMATS = {
    "mbb": {"7": [BIG_TEN_MBB_18], "2": [ACC_MBB_15], "8": [BIG_12_MBB_16], "23": [SEC_MBB_16],
            "4": [BIG_EAST_MBB_11]},
}

# Official seeds, used to test the standings and tiebreaker code (seed 1 first)
OFFICIAL_SEEDS = {
    "mbb": {
        "7": {
            2026: ["Michigan", "Nebraska", "Michigan State", "Illinois", "Wisconsin", "UCLA",
                   "Purdue", "Ohio State", "Iowa", "Indiana", "Minnesota", "Washington",
                   "USC", "Rutgers", "Northwestern", "Oregon", "Maryland", "Penn State"],
        },
        # ACC 2025-26: seeds 1-15 from the real 2026 ACC Tournament games; 16-18 from theacc.com final
        # standings. (That page lists Virginia Tech 11th and SMU 12th, but SMU played as the 11 seed:
        # it met 14 Syracuse and then 6 Louisville. SMU beat Virginia Tech head-to-head.)
        "2": {
            2026: ["Duke", "Virginia", "Miami", "North Carolina", "Clemson", "Louisville", "NC State",
                   "Florida State", "California", "Stanford", "SMU", "Virginia Tech", "Wake Forest",
                   "Syracuse", "Pittsburgh", "Notre Dame", "Boston College", "Georgia Tech"],
        },
        # Big 12 2025-26 seeds, from the official 2026 bracket
        "8": {
            2026: ["Arizona", "Houston", "Kansas", "Texas Tech", "Iowa State", "TCU", "West Virginia", "UCF",
                   "Cincinnati", "BYU", "Colorado", "Arizona State", "Baylor", "Oklahoma State",
                   "Kansas State", "Utah"],
        },
        # SEC 2025-26: every seed is pinned by who met whom in the real 2026 SEC Tournament games
        "23": {
            2026: ["Florida", "Alabama", "Arkansas", "Vanderbilt", "Tennessee", "Texas A&M", "Georgia",
                   "Missouri", "Kentucky", "Texas", "Oklahoma", "Auburn", "Mississippi State",
                   "South Carolina", "Ole Miss", "LSU"],
        },
        # Big East 2025-26: from the real 2026 Big East Tournament games (Butler 8 / Providence 9 per
        # ESPN's seeds; the games alone can't tell those two apart)
        "4": {
            2026: ["St. John's", "UConn", "Villanova", "Seton Hall", "Creighton", "DePaul", "Marquette",
                   "Butler", "Providence", "Xavier", "Georgetown"],
        },
    },
}

# Conferences whose official tiebreaker rules are coded (source of the rules).
# Others use the Big Ten's steps as a stand-in until their rules are added, and their pages say so.
OFFICIAL_TIEBREAKERS = {
    "mbb": {"7": "2025-26 Big Ten men's basketball tournament seeding rules",
            "2": "ACC men's basketball tournament tiebreaker and seeding procedure (theacc.com)",
            "8": "Phillips 66 Big 12 Tournament seeding and tiebreaker procedures, as of 2023-24 (big12sports.com)",
            "23": "SEC men's basketball tournament tiebreakers (secsports.com)",
            "4": "BIG EAST men's basketball tournament tiebreakers and seeding"},
}

# Regular-season conference games each team plays (used as a data check)
CONFERENCE_GAMES_PER_TEAM = {"mbb": {"7": 20, "2": 18, "8": 18, "23": 18, "4": 20}}


def tournament_format(sport_key, conf_id, season):
    """The format in use for a season, or None if we don't have one."""
    best = None
    for fmt in TOURNAMENT_FORMATS.get(sport_key, {}).get(conf_id, []):
        if fmt["first_season"] <= season and (best is None or fmt["first_season"] > best["first_season"]):
            best = fmt
    return best


def entry_round(fmt, seed):
    """Round number in which a seed plays its first game."""
    for _, rnd, top, bottom in fmt["games"]:
        if ("seed", seed) in (top, bottom):
            return rnd
    return None


def seed_note(fmt, seed):
    """Plain-English bye description for a seed, e.g. 'Bye to the quarterfinals'."""
    if fmt is None:
        return ""
    if seed > fmt["teams"]:
        return "Does not qualify"
    rnd = entry_round(fmt, seed)
    if rnd is None:
        return ""
    if rnd == 0:
        return "Plays in the first round"
    return f"Bye to the {fmt['round_names'][rnd].lower()}"


# How to read parts of the tiebreaker rules that aren't spelled out.
# restart_when_two_remain: when a tie of 3+ teams is cut to two teams at step 2 or later,
#   do those two go back to head-to-head? The 2025-26 rules don't say so, so the default is False.
TIEBREAK_OPTIONS = {
    "mbb": {
        "7": {"restart_when_two_remain": False},
        # ACC: two teams = head-to-head, then record vs common opponents top down. Three or more =
        # combined record among the tied teams, then common opponents top down; after any split the
        # teams still tied start over (two left = the two-team steps). No Division I step. Last resort:
        # a coin flip / drawing by the Commissioner, which we stand in for with Hareball rating.
        "2": {"restart_always": True, "use_d1": False, "last_resort": "draw"},
        # Big 12: two teams = head-to-head, record vs the standings top down, conference road winning
        # percentage, road record vs the standings top down, then a drawing. Three or more = mini
        # round-robin among the tied teams (groups it leaves tied run it again), then the same steps;
        # whenever a group is cut to two, those two start the two-team steps from head-to-head.
        # Not coded: the rule that a two-team tie at another spot settled by head-to-head is compared
        # team by team rather than as a group (it didn't come up in 2025-26).
        "8": {"restart_when_two_remain": True, "h2h_restart": True, "use_d1": False, "road_steps": True,
              "last_resort": "draw"},
        # SEC: two teams = head-to-head, then record vs the No. 1 seed, No. 2 seed and on down, then a
        # coin flip. Three or more = record among the tied teams, then record vs the seeds top down;
        # when two are left they start the two-team steps; three or more left = a drawing.
        # "vs the No. 1 seed" means one team at a time (seed_walk), not a tied group as one unit.
        "23": {"restart_when_two_remain": True, "use_d1": False, "seed_walk": True, "last_resort": "draw"},
        # Big East: head-to-head (mini-conference), then winning pct vs the team or tied group at each
        # spot top down, then total conference wins and wins vs the standings (the same as the steps
        # before when everyone plays 20 games), then NCAA NET, then a coin flip. After any split, each
        # group still tied starts over (two left = the two-team steps).
        "4": {"restart_always": True, "use_d1": False, "last_resort": "net"},
    },
}


# The official tiebreak order in plain English, shown under each conference's standings. Whatever
# we can't know ahead of time (the NCAA NET, a coin flip, a drawing) is decided by Hareball rating.
TIEBREAK_SUMMARY = {
    "mbb": {
        "7": "head-to-head, then record against the standings from the top down, then record against "
             "Division I teams, then the NCAA NET",
        "2": "head-to-head (combined record among the tied teams), then record against common opponents "
             "from the top down, starting over whenever a step splits the group, then a coin flip or drawing",
        "8": "head-to-head, then record against the standings from the top down, then conference road "
             "winning percentage, then road record against the standings from the top down, then a drawing",
        "23": "head-to-head, then record against the No. 1 seed, No. 2 seed and on down, then a coin flip "
              "(a drawing when three or more teams are still tied)",
        "4": "head-to-head, then record against the standings from the top down, starting over whenever a "
             "step splits the group, then the NCAA NET, then a coin flip",
    },
}


def tiebreak_options(sport_key, conf_id):
    """Engine settings for a conference; ones without official rules yet use the stand-in steps."""
    if conf_id not in OFFICIAL_TIEBREAKERS.get(sport_key, {}):
        return {"last_resort": "standin"}
    return TIEBREAK_OPTIONS.get(sport_key, {}).get(conf_id, {})


def tiebreak_summary(sport_key, conf_id):
    return TIEBREAK_SUMMARY.get(sport_key, {}).get(conf_id, "")


def last_resort(sport_key, conf_id):
    """'net', 'draw' or 'standin': what Hareball rating stands in for at the end of the tiebreakers."""
    return tiebreak_options(sport_key, conf_id).get("last_resort", "net")
