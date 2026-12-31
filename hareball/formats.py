"""Conference tournament formats and known results used to check our work.

A format applies from its `first_season` onward until a newer format replaces it.
If the conference changes its bracket, add a new entry here instead of editing the old one.
Seasons are named by the year they end (2026 = 2025-26).
"""

# Big Ten men's basketball, 18-team bracket (first used 2025-26, from the official 2026 bracket)
# Each game: (game id, round number, top slot, bottom slot)
# A slot is ("seed", n) or ("winner", game id); brackets that reseed also use ("pick", pool, k, via)
# (see HORIZON_MBB_11).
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

# Atlantic 10: 14 teams, all play; seeds 1-4 skip to the quarterfinals (official 2026 bracket, Taylor)
A10_MBB_14 = {
    "first_season": 2026,
    "teams": 14,
    "round_names": ["First round", "Second round", "Quarterfinals", "Semifinals", "Championship"],
    "games": [
        ("G1", 0, ("seed", 12), ("seed", 13)),
        ("G2", 0, ("seed", 11), ("seed", 14)),
        ("G3", 1, ("seed", 8), ("seed", 9)),
        ("G4", 1, ("seed", 5), ("winner", "G1")),
        ("G5", 1, ("seed", 7), ("seed", 10)),
        ("G6", 1, ("seed", 6), ("winner", "G2")),
        ("G7", 2, ("seed", 1), ("winner", "G3")),
        ("G8", 2, ("winner", "G4"), ("seed", 4)),
        ("G9", 2, ("seed", 2), ("winner", "G5")),
        ("G10", 2, ("winner", "G6"), ("seed", 3)),
        ("G11", 3, ("winner", "G7"), ("winner", "G8")),
        ("G12", 3, ("winner", "G9"), ("winner", "G10")),
        ("Final", 4, ("winner", "G11"), ("winner", "G12")),
    ],
}

# Mountain West 2025-26: 12 teams, seeds 1-4 skip to the quarterfinals (the real 2026 games)
MW_MBB_12 = {
    "first_season": 2026,
    "teams": 12,
    "round_names": ["First round", "Quarterfinals", "Semifinals", "Championship"],
    "games": [
        ("G1", 0, ("seed", 8), ("seed", 9)),
        ("G2", 0, ("seed", 5), ("seed", 12)),
        ("G3", 0, ("seed", 7), ("seed", 10)),
        ("G4", 0, ("seed", 6), ("seed", 11)),
        ("G5", 1, ("seed", 1), ("winner", "G1")),
        ("G6", 1, ("winner", "G2"), ("seed", 4)),
        ("G7", 1, ("seed", 2), ("winner", "G3")),
        ("G8", 1, ("winner", "G4"), ("seed", 3)),
        ("G9", 2, ("winner", "G5"), ("winner", "G6")),
        ("G10", 2, ("winner", "G7"), ("winner", "G8")),
        ("Final", 3, ("winner", "G9"), ("winner", "G10")),
    ],
}

# Mountain West from 2026-27: 10 teams, seeds 7-10 play first (official 2027 bracket, Taylor)
MW_MBB_10 = {
    "first_season": 2027,
    "teams": 10,
    "round_names": ["First round", "Quarterfinals", "Semifinals", "Championship"],
    "games": [
        ("G1", 0, ("seed", 9), ("seed", 8)),
        ("G2", 0, ("seed", 7), ("seed", 10)),
        ("G3", 1, ("seed", 1), ("winner", "G1")),
        ("G4", 1, ("seed", 5), ("seed", 4)),
        ("G5", 1, ("seed", 3), ("seed", 6)),
        ("G6", 1, ("seed", 2), ("winner", "G2")),
        ("G7", 2, ("winner", "G3"), ("winner", "G4")),
        ("G8", 2, ("winner", "G5"), ("winner", "G6")),
        ("Final", 3, ("winner", "G7"), ("winner", "G8")),
    ],
}

# WCC 2025-26: 12 teams, a stepladder where higher seeds enter in later rounds (the real 2026 games)
WCC_MBB_12 = {
    "first_season": 2026,
    "teams": 12,
    "round_names": ["First round", "Second round", "Third round", "Quarterfinals", "Semifinals", "Championship"],
    "games": [
        ("G1", 0, ("seed", 9), ("seed", 12)),
        ("G2", 0, ("seed", 10), ("seed", 11)),
        ("G3", 1, ("seed", 8), ("winner", "G1")),
        ("G4", 1, ("seed", 7), ("winner", "G2")),
        ("G5", 2, ("seed", 5), ("winner", "G3")),
        ("G6", 2, ("seed", 6), ("winner", "G4")),
        ("G7", 3, ("seed", 4), ("winner", "G5")),
        ("G8", 3, ("seed", 3), ("winner", "G6")),
        ("G9", 4, ("seed", 1), ("winner", "G7")),
        ("G10", 4, ("seed", 2), ("winner", "G8")),
        ("Final", 5, ("winner", "G9"), ("winner", "G10")),
    ],
}

# WCC from 2026-27: 10 teams, seeds 7-10 play first (2027 tournament page; same layout as 2014-2018)
WCC_MBB_10 = {
    "first_season": 2027,
    "teams": 10,
    "round_names": ["First round", "Quarterfinals", "Semifinals", "Championship"],
    "games": [
        ("G1", 0, ("seed", 8), ("seed", 9)),
        ("G2", 0, ("seed", 7), ("seed", 10)),
        ("G3", 1, ("seed", 1), ("winner", "G1")),
        ("G4", 1, ("seed", 4), ("seed", 5)),
        ("G5", 1, ("seed", 2), ("winner", "G2")),
        ("G6", 1, ("seed", 3), ("seed", 6)),
        ("G7", 2, ("winner", "G3"), ("winner", "G4")),
        ("G8", 2, ("winner", "G5"), ("winner", "G6")),
        ("Final", 3, ("winner", "G7"), ("winner", "G8")),
    ],
}

# American: top 10 of 13 qualify, a stepladder (official 2026 bracket, Taylor)
AMERICAN_MBB_10 = {
    "first_season": 2026,
    "teams": 10,
    "round_names": ["First round", "Second round", "Quarterfinals", "Semifinals", "Championship"],
    "games": [
        ("G1", 0, ("seed", 9), ("seed", 8)),
        ("G2", 0, ("seed", 10), ("seed", 7)),
        ("G3", 1, ("winner", "G1"), ("seed", 5)),
        ("G4", 1, ("winner", "G2"), ("seed", 6)),
        ("G5", 2, ("winner", "G3"), ("seed", 4)),
        ("G6", 2, ("winner", "G4"), ("seed", 3)),
        ("G7", 3, ("winner", "G5"), ("seed", 1)),
        ("G8", 3, ("winner", "G6"), ("seed", 2)),
        ("Final", 4, ("winner", "G7"), ("winner", "G8")),
    ],
}

# Pac-12 from 2026-27 (its first season back): 9 teams. 8 v 9 play in; the winner meets 5, then 4,
# then 1. 6 v 7, then 3, then 2 (format announced 2026; pairings from Taylor)
PAC12_MBB_9 = {
    "first_season": 2027,
    "teams": 9,
    "round_names": ["Play-in", "First round", "Quarterfinals", "Semifinals", "Championship"],
    "games": [
        ("G1", 0, ("seed", 8), ("seed", 9)),
        ("G2", 1, ("seed", 5), ("winner", "G1")),
        ("G3", 1, ("seed", 6), ("seed", 7)),
        ("G4", 2, ("seed", 4), ("winner", "G2")),
        ("G5", 2, ("seed", 3), ("winner", "G3")),
        ("G6", 3, ("seed", 1), ("winner", "G4")),
        ("G7", 3, ("seed", 2), ("winner", "G5")),
        ("Final", 4, ("winner", "G6"), ("winner", "G7")),
    ],
}

# Conference USA: top 10 qualify, seeds 1-6 skip to the quarterfinals (the real 2026 games; the
# 2026-27 league has 10 teams and keeps the same 10-team bracket)
CUSA_MBB_10 = {
    "first_season": 2026,
    "teams": 10,
    "round_names": ["First round", "Quarterfinals", "Semifinals", "Championship"],
    "games": [
        ("G1", 0, ("seed", 8), ("seed", 9)),
        ("G2", 0, ("seed", 7), ("seed", 10)),
        ("G3", 1, ("seed", 1), ("winner", "G1")),
        ("G4", 1, ("seed", 4), ("seed", 5)),
        ("G5", 1, ("seed", 2), ("winner", "G2")),
        ("G6", 1, ("seed", 3), ("seed", 6)),
        ("G7", 2, ("winner", "G3"), ("winner", "G4")),
        ("G8", 2, ("winner", "G5"), ("winner", "G6")),
        ("Final", 3, ("winner", "G7"), ("winner", "G8")),
    ],
}

# Missouri Valley: 11 teams, seeds 1-5 skip the opening round (the real 2026 games)
MVC_MBB_11 = {
    "first_season": 2026,
    "teams": 11,
    "round_names": ["Opening round", "Quarterfinals", "Semifinals", "Championship"],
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

# MAC: top 8, no byes (the real 2026 games; Taylor: same in 2026-27)
MAC_MBB_8 = {
    "first_season": 2026,
    "teams": 8,
    "round_names": ["Quarterfinals", "Semifinals", "Championship"],
    "games": [
        ("G1", 0, ("seed", 1), ("seed", 8)),
        ("G2", 0, ("seed", 4), ("seed", 5)),
        ("G3", 0, ("seed", 2), ("seed", 7)),
        ("G4", 0, ("seed", 3), ("seed", 6)),
        ("G5", 1, ("winner", "G1"), ("winner", "G2")),
        ("G6", 1, ("winner", "G3"), ("winner", "G4")),
        ("Final", 2, ("winner", "G5"), ("winner", "G6")),
    ],
}

# Sun Belt: all 14 teams, a stepladder; 1-2 enter in the semifinals, 3-4 in the quarterfinals
# (the real 2026 games)
SUN_BELT_MBB_14 = {
    "first_season": 2026,
    "teams": 14,
    "round_names": ["First round", "Second round", "Third round", "Fourth round", "Quarterfinals",
                    "Semifinals", "Championship"],
    "games": [
        ("G1", 0, ("seed", 12), ("seed", 13)),
        ("G2", 0, ("seed", 11), ("seed", 14)),
        ("G3", 1, ("seed", 9), ("winner", "G1")),
        ("G4", 1, ("seed", 10), ("winner", "G2")),
        ("G5", 2, ("seed", 8), ("winner", "G3")),
        ("G6", 2, ("seed", 7), ("winner", "G4")),
        ("G7", 3, ("seed", 5), ("winner", "G5")),
        ("G8", 3, ("seed", 6), ("winner", "G6")),
        ("G9", 4, ("seed", 4), ("winner", "G7")),
        ("G10", 4, ("seed", 3), ("winner", "G8")),
        ("G11", 5, ("seed", 1), ("winner", "G9")),
        ("G12", 5, ("seed", 2), ("winner", "G10")),
        ("Final", 6, ("winner", "G11"), ("winner", "G12")),
    ],
}

# Big West: top 8; 1-2 enter in the semifinals, 3-4 in the quarterfinals (the real 2026 games;
# Taylor: still 8 in 2026-27)
BIG_WEST_MBB_8 = {
    "first_season": 2026,
    "teams": 8,
    "round_names": ["First round", "Quarterfinals", "Semifinals", "Championship"],
    "games": [
        ("G1", 0, ("seed", 5), ("seed", 8)),
        ("G2", 0, ("seed", 6), ("seed", 7)),
        ("G3", 1, ("seed", 4), ("winner", "G1")),
        ("G4", 1, ("seed", 3), ("winner", "G2")),
        ("G5", 2, ("seed", 1), ("winner", "G3")),
        ("G6", 2, ("seed", 2), ("winner", "G4")),
        ("Final", 3, ("winner", "G5"), ("winner", "G6")),
    ],
}

# SoCon 2025-26: all 10 teams; seeds 1-6 skip the opening round (the real 2026 games)
SOCON_MBB_10 = {
    "first_season": 2026,
    "teams": 10,
    "round_names": ["First round", "Quarterfinals", "Semifinals", "Championship"],
    "games": [
        ("G1", 0, ("seed", 8), ("seed", 9)),
        ("G2", 0, ("seed", 7), ("seed", 10)),
        ("G3", 1, ("seed", 1), ("winner", "G1")),
        ("G4", 1, ("seed", 4), ("seed", 5)),
        ("G5", 1, ("seed", 2), ("winner", "G2")),
        ("G6", 1, ("seed", 3), ("seed", 6)),
        ("G7", 2, ("winner", "G3"), ("winner", "G4")),
        ("G8", 2, ("winner", "G5"), ("winner", "G6")),
        ("Final", 3, ("winner", "G7"), ("winner", "G8")),
    ],
}

# SoCon 2026-27: 11 teams with Tennessee Tech; seeds 1-5 skip the opening round (2027 tournament page)
SOCON_MBB_11 = {
    "first_season": 2027,
    "teams": 11,
    "round_names": ["First round", "Quarterfinals", "Semifinals", "Championship"],
    "games": [
        ("G1", 0, ("seed", 10), ("seed", 11)),
        ("G2", 0, ("seed", 8), ("seed", 9)),
        ("G3", 0, ("seed", 6), ("seed", 7)),
        ("G4", 1, ("seed", 1), ("winner", "G1")),
        ("G5", 1, ("seed", 2), ("winner", "G2")),
        ("G6", 1, ("seed", 3), ("winner", "G3")),
        ("G7", 1, ("seed", 4), ("seed", 5)),
        ("G8", 2, ("winner", "G4"), ("winner", "G7")),
        ("G9", 2, ("winner", "G5"), ("winner", "G6")),
        ("Final", 3, ("winner", "G8"), ("winner", "G9")),
    ],
}

# CAA: all 13 teams; 12-13 open, 5-8 enter in the second round, 1-4 in the quarterfinals
# (the real 2026 games; same 13 members in 2026-27)
CAA_MBB_13 = {
    "first_season": 2026,
    "teams": 13,
    "round_names": ["First round", "Second round", "Quarterfinals", "Semifinals", "Championship"],
    "games": [
        ("G1", 0, ("seed", 12), ("seed", 13)),
        ("G2", 1, ("seed", 8), ("seed", 9)),
        ("G3", 1, ("seed", 5), ("winner", "G1")),
        ("G4", 1, ("seed", 7), ("seed", 10)),
        ("G5", 1, ("seed", 6), ("seed", 11)),
        ("G6", 2, ("seed", 1), ("winner", "G2")),
        ("G7", 2, ("seed", 4), ("winner", "G3")),
        ("G8", 2, ("seed", 2), ("winner", "G4")),
        ("G9", 2, ("seed", 3), ("winner", "G5")),
        ("G10", 3, ("winner", "G6"), ("winner", "G7")),
        ("G11", 3, ("winner", "G8"), ("winner", "G9")),
        ("Final", 4, ("winner", "G10"), ("winner", "G11")),
    ],
}

# Ivy League: top 4 (Ivy Madness), 1 v 4 and 2 v 3
IVY_MBB_4 = {
    "first_season": 2026,
    "teams": 4,
    "round_names": ["Semifinals", "Championship"],
    "games": [
        ("G1", 0, ("seed", 1), ("seed", 4)),
        ("G2", 0, ("seed", 2), ("seed", 3)),
        ("Final", 1, ("winner", "G1"), ("winner", "G2")),
    ],
}

# Southland: top 8; 1-2 enter in the semifinals, 3-4 in the quarterfinals (the real 2026 games;
# same 12 members in 2026-27)
SOUTHLAND_MBB_8 = {
    "first_season": 2026,
    "teams": 8,
    "round_names": ["First round", "Quarterfinals", "Semifinals", "Championship"],
    "games": [
        ("G1", 0, ("seed", 5), ("seed", 8)),
        ("G2", 0, ("seed", 6), ("seed", 7)),
        ("G3", 1, ("seed", 4), ("winner", "G1")),
        ("G4", 1, ("seed", 3), ("winner", "G2")),
        ("G5", 2, ("seed", 1), ("winner", "G3")),
        ("G6", 2, ("seed", 2), ("winner", "G4")),
        ("Final", 3, ("winner", "G5"), ("winner", "G6")),
    ],
}

# Summit 2025-26: all 9 teams, 8 v 9 first (the real 2026 games)
SUMMIT_MBB_9 = {
    "first_season": 2026,
    "teams": 9,
    "round_names": ["First round", "Quarterfinals", "Semifinals", "Championship"],
    "games": [
        ("G1", 0, ("seed", 8), ("seed", 9)),
        ("G2", 1, ("seed", 1), ("winner", "G1")),
        ("G3", 1, ("seed", 4), ("seed", 5)),
        ("G4", 1, ("seed", 2), ("seed", 7)),
        ("G5", 1, ("seed", 3), ("seed", 6)),
        ("G6", 2, ("winner", "G2"), ("winner", "G3")),
        ("G7", 2, ("winner", "G4"), ("winner", "G5")),
        ("Final", 3, ("winner", "G6"), ("winner", "G7")),
    ],
}

# Summit 2026-27: 8 teams after Denver left, no byes (2027 tournament page)
SUMMIT_MBB_8 = {
    "first_season": 2027,
    "teams": 8,
    "round_names": ["Quarterfinals", "Semifinals", "Championship"],
    "games": [
        ("G1", 0, ("seed", 1), ("seed", 8)),
        ("G2", 0, ("seed", 4), ("seed", 5)),
        ("G3", 0, ("seed", 2), ("seed", 7)),
        ("G4", 0, ("seed", 3), ("seed", 6)),
        ("G5", 1, ("winner", "G1"), ("winner", "G2")),
        ("G6", 1, ("winner", "G3"), ("winner", "G4")),
        ("Final", 2, ("winner", "G5"), ("winner", "G6")),
    ],
}

# Big Sky 2025-26: all 10 teams; seeds 1-6 skip the opening round (the real 2026 games)
BIG_SKY_MBB_10 = {
    "first_season": 2026,
    "teams": 10,
    "round_names": ["First round", "Quarterfinals", "Semifinals", "Championship"],
    "games": [
        ("G1", 0, ("seed", 9), ("seed", 10)),
        ("G2", 0, ("seed", 7), ("seed", 8)),
        ("G3", 1, ("seed", 1), ("winner", "G1")),
        ("G4", 1, ("seed", 4), ("seed", 5)),
        ("G5", 1, ("seed", 2), ("winner", "G2")),
        ("G6", 1, ("seed", 3), ("seed", 6)),
        ("G7", 2, ("winner", "G3"), ("winner", "G4")),
        ("G8", 2, ("winner", "G5"), ("winner", "G6")),
        ("Final", 3, ("winner", "G7"), ("winner", "G8")),
    ],
}

# Big Sky 2026-27: 11 teams. Not announced; Taylor chose the layout bball.notnothing uses:
# 10 v 11, the winner plays 9, 7 v 8, then 1-6 join in the quarterfinals
BIG_SKY_MBB_11 = {
    "first_season": 2027,
    "teams": 11,
    "round_names": ["First round", "Second round", "Quarterfinals", "Semifinals", "Championship"],
    "games": [
        ("G1", 0, ("seed", 10), ("seed", 11)),
        ("G2", 1, ("seed", 9), ("winner", "G1")),
        ("G3", 1, ("seed", 7), ("seed", 8)),
        ("G4", 2, ("seed", 1), ("winner", "G2")),
        ("G5", 2, ("seed", 4), ("seed", 5)),
        ("G6", 2, ("seed", 2), ("winner", "G3")),
        ("G7", 2, ("seed", 3), ("seed", 6)),
        ("G8", 3, ("winner", "G4"), ("winner", "G5")),
        ("G9", 3, ("winner", "G6"), ("winner", "G7")),
        ("Final", 4, ("winner", "G8"), ("winner", "G9")),
    ],
}

# ASUN 2025-26: all 12 teams; seeds 1-4 skip the first round (the real 2026 games)
ASUN_MBB_12 = {
    "first_season": 2026,
    "teams": 12,
    "round_names": ["First round", "Quarterfinals", "Semifinals", "Championship"],
    "games": [
        ("G1", 0, ("seed", 8), ("seed", 9)),
        ("G2", 0, ("seed", 5), ("seed", 12)),
        ("G3", 0, ("seed", 7), ("seed", 10)),
        ("G4", 0, ("seed", 6), ("seed", 11)),
        ("G5", 1, ("seed", 1), ("winner", "G1")),
        ("G6", 1, ("seed", 4), ("winner", "G2")),
        ("G7", 1, ("seed", 2), ("winner", "G3")),
        ("G8", 1, ("seed", 3), ("winner", "G4")),
        ("G9", 2, ("winner", "G5"), ("winner", "G6")),
        ("G10", 2, ("winner", "G7"), ("winner", "G8")),
        ("Final", 3, ("winner", "G9"), ("winner", "G10")),
    ],
}

# Top 8 as a stepladder: 5-8 open, 3-4 enter in the quarterfinals, 1-2 in the semifinals.
# ASUN 2026-27 (asunsports.org, Oct. 2026; pairings per Taylor), OVC (the real 2026 games and the 2027
# page) and the UAC (its official 2027 bracket)
def _stepladder_8(first_season):
    return {
        "first_season": first_season,
        "teams": 8,
        "round_names": ["First round", "Quarterfinals", "Semifinals", "Championship"],
        "games": [
            ("G1", 0, ("seed", 5), ("seed", 8)),
            ("G2", 0, ("seed", 6), ("seed", 7)),
            ("G3", 1, ("seed", 4), ("winner", "G1")),
            ("G4", 1, ("seed", 3), ("winner", "G2")),
            ("G5", 2, ("seed", 1), ("winner", "G3")),
            ("G6", 2, ("seed", 2), ("winner", "G4")),
            ("Final", 3, ("winner", "G5"), ("winner", "G6")),
        ],
    }


ASUN_MBB_8 = _stepladder_8(2027)
OVC_MBB_8 = _stepladder_8(2026)
UAC_MBB_8 = _stepladder_8(2027)

# Big South: all 9 teams, 8 v 9 first (the real 2026 games; same 9 members in 2026-27)
BIG_SOUTH_MBB_9 = {
    "first_season": 2026,
    "teams": 9,
    "round_names": ["First round", "Quarterfinals", "Semifinals", "Championship"],
    "games": [
        ("G1", 0, ("seed", 8), ("seed", 9)),
        ("G2", 1, ("seed", 1), ("winner", "G1")),
        ("G3", 1, ("seed", 4), ("seed", 5)),
        ("G4", 1, ("seed", 2), ("seed", 7)),
        ("G5", 1, ("seed", 3), ("seed", 6)),
        ("G6", 2, ("winner", "G2"), ("winner", "G3")),
        ("G7", 2, ("winner", "G4"), ("winner", "G5")),
        ("Final", 3, ("winner", "G6"), ("winner", "G7")),
    ],
}

# Patriot League: all 10 teams at the higher seed's gym; seeds 1-6 skip the first round (the real 2026
# games; same 10 members in 2026-27)
PATRIOT_MBB_10 = {
    "first_season": 2026,
    "teams": 10,
    "round_names": ["First round", "Quarterfinals", "Semifinals", "Championship"],
    "games": [
        ("G1", 0, ("seed", 8), ("seed", 9)),
        ("G2", 0, ("seed", 7), ("seed", 10)),
        ("G3", 1, ("seed", 1), ("winner", "G1")),
        ("G4", 1, ("seed", 4), ("seed", 5)),
        ("G5", 1, ("seed", 2), ("winner", "G2")),
        ("G6", 1, ("seed", 3), ("seed", 6)),
        ("G7", 2, ("winner", "G3"), ("winner", "G4")),
        ("G8", 2, ("winner", "G5"), ("winner", "G6")),
        ("Final", 3, ("winner", "G7"), ("winner", "G8")),
    ],
}

# Horizon League: all 11 eligible teams; the bracket RESEEDS. 10 v 11 play in; the first round is on
# campuses (1 v the play-in winner, 2v9, 3v8, 4v7, 5v6); of the five winners, the two lowest seeds play
# each other, then the semifinals are highest seed left v lowest and the other two (the real 2026 games;
# Taylor: same in 2026-27, with Detroit Mercy not eligible).
# A ("pick", pool, k, via) slot is the k-th best seed among the teams that pool's slots hold; `via` is
# only where the bracket picture draws it from (the usual path), not who plays there.
HORIZON_MBB_11 = {
    "first_season": 2026,
    "teams": 11,
    "round_names": ["Play-in", "First round", "Second round", "Semifinals", "Championship"],
    "pools": {
        "R1": [("winner", "G2"), ("winner", "G3"), ("winner", "G4"), ("winner", "G5"), ("winner", "G6")],
        "SF": [("pick", "R1", 1, "G2"), ("pick", "R1", 2, "G3"), ("pick", "R1", 3, "G4"), ("winner", "G7")],
    },
    "games": [
        ("G1", 0, ("seed", 10), ("seed", 11)),
        ("G2", 1, ("seed", 1), ("winner", "G1")),
        ("G3", 1, ("seed", 2), ("seed", 9)),
        ("G4", 1, ("seed", 3), ("seed", 8)),
        ("G5", 1, ("seed", 4), ("seed", 7)),
        ("G6", 1, ("seed", 5), ("seed", 6)),
        ("G7", 2, ("pick", "R1", 4, "G5"), ("pick", "R1", 5, "G6")),
        ("G8", 3, ("pick", "SF", 1, "G2"), ("pick", "SF", 4, "G7")),
        ("G9", 3, ("pick", "SF", 2, "G3"), ("pick", "SF", 3, "G4")),
        ("Final", 4, ("winner", "G8"), ("winner", "G9")),
    ],
}


# Top 8 at the higher seed's gym, reseeded after the quarterfinals (highest seed left v lowest).
# NEC (the real 2026 games; necsports.com, July 2026: same in 2026-27) and America East (the real
# 2025 and 2026 games)
def _reseeded_8(first_season):
    return {
        "first_season": first_season,
        "teams": 8,
        "round_names": ["Quarterfinals", "Semifinals", "Championship"],
        "pools": {"QF": [("winner", "G1"), ("winner", "G2"), ("winner", "G3"), ("winner", "G4")]},
        "games": [
            ("G1", 0, ("seed", 1), ("seed", 8)),
            ("G2", 0, ("seed", 4), ("seed", 5)),
            ("G3", 0, ("seed", 2), ("seed", 7)),
            ("G4", 0, ("seed", 3), ("seed", 6)),
            ("G5", 1, ("pick", "QF", 1, "G1"), ("pick", "QF", 4, "G2")),
            ("G6", 1, ("pick", "QF", 2, "G3"), ("pick", "QF", 3, "G4")),
            ("Final", 2, ("winner", "G5"), ("winner", "G6")),
        ],
    }


NEC_MBB_8 = _reseeded_8(2026)
AMERICA_EAST_MBB_8 = _reseeded_8(2026)

# Plain top 8: 1v8, 4v5, 2v7, 3v6, no reseeding. MEAC 2026-27 (Taylor: a standard 8-team bracket when
# all 8 play, as in 2025)
MEAC_MBB_8 = {
    "first_season": 2027,
    "teams": 8,
    "round_names": ["Quarterfinals", "Semifinals", "Championship"],
    "games": [
        ("G1", 0, ("seed", 1), ("seed", 8)),
        ("G2", 0, ("seed", 4), ("seed", 5)),
        ("G3", 0, ("seed", 2), ("seed", 7)),
        ("G4", 0, ("seed", 3), ("seed", 6)),
        ("G5", 1, ("winner", "G1"), ("winner", "G2")),
        ("G6", 1, ("winner", "G3"), ("winner", "G4")),
        ("Final", 2, ("winner", "G5"), ("winner", "G6")),
    ],
}

# MEAC 2025-26: 7 eligible teams (Coppin State out, APR) at Norfolk Scope; No. 1 skips the
# quarterfinals (the real 2026 games)
MEAC_MBB_7 = {
    "first_season": 2026,
    "teams": 7,
    "round_names": ["Quarterfinals", "Semifinals", "Championship"],
    "games": [
        ("G1", 0, ("seed", 2), ("seed", 7)),
        ("G2", 0, ("seed", 4), ("seed", 5)),
        ("G3", 0, ("seed", 3), ("seed", 6)),
        ("G4", 1, ("seed", 1), ("winner", "G2")),
        ("G5", 1, ("winner", "G3"), ("winner", "G1")),
        ("Final", 2, ("winner", "G4"), ("winner", "G5")),
    ],
}

# MAAC: top 10 of 13 in Atlantic City; seeds 1-6 skip the first round (the real 2026 games; same 13
# members in 2026-27)
MAAC_MBB_10 = {
    "first_season": 2026,
    "teams": 10,
    "round_names": ["First round", "Quarterfinals", "Semifinals", "Championship"],
    "games": [
        ("G1", 0, ("seed", 8), ("seed", 9)),
        ("G2", 0, ("seed", 7), ("seed", 10)),
        ("G3", 1, ("seed", 1), ("winner", "G1")),
        ("G4", 1, ("seed", 4), ("seed", 5)),
        ("G5", 1, ("seed", 2), ("winner", "G2")),
        ("G6", 1, ("seed", 3), ("seed", 6)),
        ("G7", 2, ("winner", "G3"), ("winner", "G4")),
        ("G8", 2, ("winner", "G5"), ("winner", "G6")),
        ("Final", 3, ("winner", "G7"), ("winner", "G8")),
    ],
}

# SWAC 2025-26: all 12 in College Park, Ga.; 9-12 open, 7-8 enter in the second round, 1-6 in the
# quarterfinals (the real 2026 games)
SWAC_MBB_12 = {
    "first_season": 2026,
    "teams": 12,
    "round_names": ["First round", "Second round", "Quarterfinals", "Semifinals", "Championship"],
    "games": [
        ("G1", 0, ("seed", 10), ("seed", 11)),
        ("G2", 0, ("seed", 9), ("seed", 12)),
        ("G3", 1, ("seed", 8), ("winner", "G1")),
        ("G4", 1, ("seed", 7), ("winner", "G2")),
        ("G5", 2, ("seed", 1), ("winner", "G3")),
        ("G6", 2, ("seed", 4), ("seed", 5)),
        ("G7", 2, ("seed", 2), ("winner", "G4")),
        ("G8", 2, ("seed", 3), ("seed", 6)),
        ("G9", 3, ("winner", "G5"), ("winner", "G6")),
        ("G10", 3, ("winner", "G7"), ("winner", "G8")),
        ("Final", 4, ("winner", "G9"), ("winner", "G10")),
    ],
}

# SWAC from 2026-27: top 10 as a stepladder; 7-10 open, 5-6 enter in the second round, 3-4 in the
# quarterfinals, 1-2 in the semifinals (swac.org, June 2026, and the 2027 tournament page)
SWAC_MBB_10 = {
    "first_season": 2027,
    "teams": 10,
    "round_names": ["First round", "Second round", "Quarterfinals", "Semifinals", "Championship"],
    "games": [
        ("G1", 0, ("seed", 8), ("seed", 9)),
        ("G2", 0, ("seed", 7), ("seed", 10)),
        ("G3", 1, ("seed", 5), ("winner", "G1")),
        ("G4", 1, ("seed", 6), ("winner", "G2")),
        ("G5", 2, ("seed", 4), ("winner", "G3")),
        ("G6", 2, ("seed", 3), ("winner", "G4")),
        ("G7", 3, ("seed", 1), ("winner", "G5")),
        ("G8", 3, ("seed", 2), ("winner", "G6")),
        ("Final", 4, ("winner", "G7"), ("winner", "G8")),
    ],
}

TOURNAMENT_FORMATS = {
    "mbb": {"7": [BIG_TEN_MBB_18], "2": [ACC_MBB_15], "8": [BIG_12_MBB_16], "23": [SEC_MBB_16],
            "4": [BIG_EAST_MBB_11], "3": [A10_MBB_14], "44": [MW_MBB_12, MW_MBB_10],
            "29": [WCC_MBB_12, WCC_MBB_10], "62": [AMERICAN_MBB_10], "21": [PAC12_MBB_9],
            "11": [CUSA_MBB_10], "18": [MVC_MBB_11], "14": [MAC_MBB_8], "27": [SUN_BELT_MBB_14],
            "9": [BIG_WEST_MBB_8], "24": [SOCON_MBB_10, SOCON_MBB_11], "10": [CAA_MBB_13],
            "12": [IVY_MBB_4], "25": [SOUTHLAND_MBB_8], "49": [SUMMIT_MBB_9, SUMMIT_MBB_8],
            "5": [BIG_SKY_MBB_10, BIG_SKY_MBB_11], "30": [UAC_MBB_8], "46": [ASUN_MBB_12, ASUN_MBB_8],
            "6": [BIG_SOUTH_MBB_9], "20": [OVC_MBB_8], "22": [PATRIOT_MBB_10],
            "45": [HORIZON_MBB_11], "19": [NEC_MBB_8], "13": [MAAC_MBB_10], "1": [AMERICA_EAST_MBB_8],
            "26": [SWAC_MBB_12, SWAC_MBB_10], "16": [MEAC_MBB_7, MEAC_MBB_8]},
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
        # Atlantic 10 2025-26: the conference's final standings (Taylor), matching the real 2026 games
        "3": {
            2026: ["Saint Louis", "VCU", "Saint Joseph's", "Dayton", "George Mason", "Davidson", "Duquesne",
                   "Fordham", "George Washington", "Rhode Island", "Richmond", "La Salle", "St. Bonaventure",
                   "Loyola Chicago"],
        },
        # Mountain West 2025-26: seeds from the 2026 tournament bracket (Taylor), matching the real games
        "44": {
            2026: ["Utah State", "San Diego State", "New Mexico", "Grand Canyon", "Nevada", "Boise State",
                   "Colorado State", "UNLV", "Wyoming", "Fresno State", "San José State", "Air Force"],
        },
        # WCC 2025-26: seeds from the 2026 tournament page (Taylor), matching the real games
        "29": {
            2026: ["Gonzaga", "Saint Mary's", "Santa Clara", "Oregon State", "San Francisco", "Pacific",
                   "Seattle U", "Washington State", "Portland", "Loyola Marymount", "San Diego", "Pepperdine"],
        },
        # American 2025-26: seeds 1-10 from theamerican.org's 2026 tournament page; 11-13 by record.
        # (ESPN's seed list for this conference is wrong.)
        "62": {
            2026: ["South Florida", "Wichita State", "Tulsa", "UAB", "Charlotte", "North Texas",
                   "Florida Atlantic", "Memphis", "Tulane", "Temple", "Rice", "East Carolina", "UTSA"],
        },
        # Conference USA 2025-26: seeds from the 2026 tournament page (Taylor); UTEP and Delaware
        # didn't qualify
        "11": {
            2026: ["Liberty", "Sam Houston", "Western Kentucky", "Louisiana Tech", "Middle Tennessee",
                   "Kennesaw State", "Jacksonville State", "Florida International", "Missouri State",
                   "New Mexico State", "UTEP", "Delaware"],
        },
        # Missouri Valley 2025-26: seeds from the 2026 tournament page (Taylor). Both ties went to the
        # NCAA NET, whose ranks are in data/inputs/mbb_net_ranks.csv
        "18": {
            2026: ["Belmont", "Bradley", "Illinois State", "Murray State", "UIC", "Northern Iowa", "Valparaiso",
                   "Southern Illinois", "Drake", "Indiana State", "Evansville"],
        },
        # MAC 2025-26: seeds 1-8 and the five non-qualifiers from the 2026 tournament page (Taylor)
        "14": {
            2026: ["Miami (OH)", "Akron", "Kent State", "Toledo", "Bowling Green", "Ohio", "Buffalo",
                   "Massachusetts", "Ball State", "Central Michigan", "Western Michigan", "Northern Illinois",
                   "Eastern Michigan"],
        },
        # Sun Belt 2025-26: seeds from the 2026 tournament page (Taylor), matching the real games
        "27": {
            2026: ["Troy", "Marshall", "Coastal Carolina", "App State", "Texas State", "South Alabama",
                   "Arkansas State", "Southern Miss", "James Madison", "Georgia Southern", "Old Dominion",
                   "Louisiana", "Georgia State", "UL Monroe"],
        },
        # Big West 2025-26: seeds from the 2026 tournament page (Taylor); the last three didn't qualify
        "9": {
            2026: ["UC Irvine", "Hawai'i", "Cal State Fullerton", "Cal State Northridge", "UC San Diego",
                   "UC Davis", "UC Santa Barbara", "Cal Poly", "Long Beach State", "UC Riverside",
                   "Cal State Bakersfield"],
        },
        # SoCon 2025-26: seeds from the 2026 tournament page (Taylor), matching the real games
        "24": {
            2026: ["East Tennessee State", "Wofford", "Samford", "Mercer", "Western Carolina", "Furman",
                   "UNC Greensboro", "Chattanooga", "The Citadel", "VMI"],
        },
        # CAA 2025-26: seeds from the 2026 tournament page (Taylor), matching the real games
        "10": {
            2026: ["UNC Wilmington", "Charleston", "Hofstra", "Monmouth", "Drexel", "William & Mary", "Towson",
                   "Stony Brook", "Campbell", "Hampton", "Elon", "North Carolina A&T", "Northeastern"],
        },
        # Ivy League 2025-26: top 4 from the 2026 tournament page (Taylor); 5-8 from its standings notes
        "12": {
            2026: ["Yale", "Harvard", "Pennsylvania", "Cornell", "Princeton", "Dartmouth", "Columbia", "Brown"],
        },
        # Southland 2025-26: seeds from the 2026 tournament page (Taylor); the last four didn't qualify
        "25": {
            2026: ["Stephen F. Austin", "McNeese", "UT Rio Grande Valley", "Texas A&M-Corpus Christi",
                   "LSU New Orleans", "Nicholls", "Northwestern State", "Houston Christian", "Incarnate Word",
                   "Lamar", "East Texas A&M", "SE Louisiana"],
        },
        # Summit 2025-26: seeds from the 2026 tournament page (Taylor), matching the real games
        "49": {
            2026: ["North Dakota State", "St. Thomas", "North Dakota", "South Dakota", "Omaha", "Denver",
                   "South Dakota State", "Oral Roberts", "Kansas City"],
        },
        # Big Sky 2025-26: seeds from the 2026 tournament page (Taylor), matching the real games
        "5": {
            2026: ["Portland State", "Montana State", "Eastern Washington", "Montana", "Northern Colorado",
                   "Weber State", "Idaho", "Sacramento State", "Idaho State", "Northern Arizona"],
        },
        # ASUN 2025-26: seeds from the 2026 tournament page (Taylor), matching the real games
        "46": {
            2026: ["Central Arkansas", "Austin Peay", "Queens University", "Lipscomb", "Florida Gulf Coast",
                   "West Georgia", "Eastern Kentucky", "Bellarmine", "Jacksonville", "Stetson", "North Florida",
                   "North Alabama"],
        },
        # Big South 2025-26: seeds from the 2026 tournament page (Taylor), matching the real games
        "6": {
            2026: ["High Point", "Winthrop", "Radford", "UNC Asheville", "Longwood", "Presbyterian",
                   "Charleston Southern", "South Carolina Upstate", "Gardner-Webb"],
        },
        # OVC 2025-26: seeds from the 2026 tournament page (Taylor); the last three didn't qualify
        "20": {
            2026: ["Tennessee State", "Morehead State", "Southeast Missouri State", "UT Martin", "SIU Edwardsville",
                   "Lindenwood", "Little Rock", "Eastern Illinois", "Tennessee Tech", "Southern Indiana",
                   "Western Illinois"],
        },
        # Horizon League 2025-26: seeds from the 2026 tournament page (Taylor), matching the real games
        "45": {
            2026: ["Wright State", "Robert Morris", "Detroit Mercy", "Oakland", "Green Bay", "Purdue Fort Wayne",
                   "Northern Kentucky", "Milwaukee", "Youngstown State", "Cleveland State", "IU Indianapolis"],
        },
        # Patriot League 2025-26: seeds from the 2026 tournament page (Taylor), matching the real games
        "22": {
            2026: ["Navy", "Lehigh", "Colgate", "Boston University", "American University", "Loyola Maryland",
                   "Lafayette", "Bucknell", "Army", "Holy Cross"],
        },
        # NEC 2025-26: seeds from the 2026 tournament page (Taylor); New Haven wasn't eligible (Division I
        # transition) and Saint Francis finished 9th
        "19": {
            2026: ["Long Island University", "Central Connecticut", "Mercyhurst", "Le Moyne", "Stonehill",
                   "Fairleigh Dickinson", "Wagner", "Chicago State"],
        },
        # MAAC 2025-26: seeds from the 2026 tournament page (Taylor); the last three didn't qualify
        "13": {
            2026: ["Merrimack", "Saint Peter's", "Siena", "Quinnipiac", "Marist", "Mount St. Mary's", "Fairfield",
                   "Iona", "Sacred Heart", "Manhattan", "Niagara", "Canisius", "Rider"],
        },
        # America East 2025-26: seeds from the 2026 tournament page (Taylor); Binghamton didn't qualify
        "1": {
            2026: ["UMBC", "Vermont", "NJIT", "UMass Lowell", "UAlbany", "Maine", "Bryant", "New Hampshire",
                   "Binghamton"],
        },
        # SWAC 2025-26: seeds from the 2026 tournament page (Taylor), matching the real games
        "26": {
            2026: ["Bethune-Cookman", "Florida A&M", "Southern", "Texas Southern", "Alabama A&M",
                   "Arkansas-Pine Bluff", "Jackson State", "Prairie View A&M", "Grambling", "Alabama State",
                   "Alcorn State", "Mississippi Valley State"],
        },
        # MEAC 2025-26: seeds from the 2026 tournament page (Taylor); Coppin State wasn't eligible (APR)
        "16": {
            2026: ["Howard", "Morgan State", "North Carolina Central", "Norfolk State", "South Carolina State",
                   "Maryland Eastern Shore", "Delaware State"],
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
            "4": "BIG EAST men's basketball tournament tiebreakers and seeding",
            "3": "Atlantic 10 men's basketball championship tiebreaker procedures (atlantic10.com, Nov. 2026)",
            "44": "Mountain West men's basketball tournament tiebreakers (as reported by Sports Illustrated, 2026)",
            "29": "WCC tournament tiebreakers (as listed on Wikipedia; the WCC doesn't publish them)",
            "62": "American Conference handbook, sections 3.8-3.9 (two-team and multiple-team ties)",
            "21": "Pac-12 basketball tiebreakers as reported so far (not yet published by the conference)",
            "11": "Conference USA tiebreakers as applied in its 2024 and 2026 tournaments (C-USA doesn't "
                  "publish them; Wikipedia's tournament pages)",
            "18": "State Farm MVC Tournament men's basketball tiebreaker",
            "14": "MAC men's basketball tournament tie-breaker procedures (getsomemaction.com, 2023)",
            "27": "Sun Belt men's basketball championship tiebreakers (sunbeltsports.org, 2023)",
            "9": "Big West Basketball Championships Manual, seeding and tie-breaking guidelines",
            "24": "SoCon tiebreakers as applied in its tournaments (the SoCon doesn't publish them; Wikipedia's "
                  "2022 tournament page)",
            "10": "CAA men's basketball championship tiebreaker procedures (caasports.com, 2022)",
            "12": "Ivy League men's basketball tournament tiebreaker (ivyleague.com, 2024)",
            "25": "Southland Conference basketball tournament tiebreakers (southland.org, 2013), with the NCAA "
                  "NET in place of the RPI",
            "49": "Summit League tournament tiebreakers (as listed on Wikipedia; not published by the league)",
            "5": "Big Sky men's basketball championship policies (bigskyconf.com, 2014-15), with the NCAA NET in "
                 "place of the RPI",
            "30": "UAC basketball tiebreakers as reported (not published by the conference)",
            "46": "ASUN tournament tiebreakers (as listed on Wikipedia's 2026 tournament page)",
            "6": "Big South men's basketball seeding tiebreaker (bigsouthsports.com), with the NCAA NET in place of "
                 "the RPI",
            "20": "OVC men's and women's basketball tiebreaker (ovcsports.com, 2024)",
            "22": "Patriot League tournament tiebreakers (as listed on Wikipedia's 2026 tournament page)",
            "45": "Horizon League men's basketball tiebreaker (horizonleague.org, 2019)",
            "19": "NEC men's basketball tiebreaker policy (necsports.com, 2021)",
            "13": "MAAC men's basketball tiebreaker procedures (themetro.org, 2018; the conference's 2021 listing "
                  "agrees)",
            "1": "America East tiebreakers as applied in its 2025 and 2026 tournaments (Wikipedia's tournament "
                 "pages; the conference doesn't publish them)",
            "26": "SWAC men's basketball seeding tiebreakers (swac.org, revised June 2026)",
            "16": "MEAC men's basketball tiebreakers (as listed by ConferenceCentral Sports; the conference doesn't "
                  "publish them)"},
}

# Regular-season conference games each team plays (used as a data check)
# A number, or {first season: number} when it changed (the latest season at or before applies).
# None = no check (WCC 2026-27: Loyola Marymount and Pepperdine play 17, everyone else 16)
CONFERENCE_GAMES_PER_TEAM = {"mbb": {"7": 20, "2": 18, "8": 18, "23": 18, "4": 20, "3": 18,
                                     "44": {2026: 20, 2027: 18}, "29": {2026: 18, 2027: None}, "62": 18,
                                     "21": 16, "11": {2026: 20, 2027: 18}, "18": 20,
                                     "14": {2026: 18, 2027: 22}, "27": 18, "9": {2026: 20, 2027: 22},
                                     "24": {2026: 18, 2027: 20}, "10": 18, "12": 14, "25": 22,
                                     "49": {2026: 16, 2027: 14}, "5": {2026: 18, 2027: 20},
                                     "30": {2026: None, 2027: 16}, "46": {2026: 18, 2027: 14}, "6": 16,
                                     "20": {2026: 20, 2027: 16}, "22": 18,
                                     "45": 20, "19": {2026: 18, 2027: 16}, "13": 20, "1": 16, "26": 18,
                                     "16": 14}}


def conference_games(sport_key, conf_id, season):
    """Regular-season conference games each team plays that season, or None if unknown."""
    n = CONFERENCE_GAMES_PER_TEAM.get(sport_key, {}).get(conf_id)
    if isinstance(n, dict):
        past = [s for s in n if s <= season]
        return n[max(past)] if past else None
    return n

# Conferences whose rules are coded but not yet confirmed. They stay "Coming soon" / provisional,
# with this note on their page, until Taylor says they've been properly tested.
PROVISIONAL_RULES = {
    "mbb": {"21": "The Pac-12 hasn't published its tiebreakers for its first season back, so these are the "
                  "rules reported so far. Seeds may change once the conference confirms them.",
            "30": "The UAC hasn't published its tiebreakers for its first season, so these are the rules reported "
                  "so far. Seeds may change once the conference confirms them."},
}


# Teams barred from their conference tournament, by season (team ids). They stay in the standings where
# their record puts them for the tiebreakers, then are listed last so the seeds skip them.
INELIGIBLE = {
    "mbb": {"45": {2027: ["2174"]},    # Detroit Mercy, 2026-27 Horizon League (NCAA APR standards)
            "26": {2027: ["2010"]},    # Alabama A&M, 2026-27 SWAC (APR)
            "19": {2026: ["2441"]},    # New Haven, 2025-26 NEC (first Division I transition year)
            "16": {2026: ["2154"]}},   # Coppin State, 2025-26 MEAC (APR)
}

# Teams that play in their conference tournament but can't go to the NCAA Tournament (Division I
# transition), by season. UPDATE EVERY SEASON (Taylor's list for 2026-27). If one wins its conference
# tournament, the NCAA bid (and the Ticket Punched post) goes to someone else: see BID_RULES.
NCAA_INELIGIBLE = {
    "mbb": {2027: ["2385", "2441", "2698"]},   # Mercyhurst, New Haven (NEC), West Georgia (UAC)
}

# Who takes the NCAA bid when an NCAA-ineligible team wins the conference tournament.
# "runner_up" (the default): the title-game loser.
# "nec": the runner-up; if both finalists are ineligible, the winner of an extra game between the two
#   semifinal losers (necsports.com, July 2026).
BID_RULES = {"mbb": {"19": "nec"}}


def ncaa_ineligible(sport_key, season):
    return set(NCAA_INELIGIBLE.get(sport_key, {}).get(season, []))


def bid_rule(sport_key, conf_id):
    return BID_RULES.get(sport_key, {}).get(conf_id, "runner_up")


def ineligible(sport_key, conf_id, season):
    return list(INELIGIBLE.get(sport_key, {}).get(conf_id, {}).get(season, []))


def provisional_note(sport_key, conf_id):
    return PROVISIONAL_RULES.get(sport_key, {}).get(conf_id, "")


def tournament_format(sport_key, conf_id, season):
    """The format in use for a season, or None if we don't have one."""
    best = None
    for fmt in TOURNAMENT_FORMATS.get(sport_key, {}).get(conf_id, []):
        if fmt["first_season"] <= season and (best is None or fmt["first_season"] > best["first_season"]):
            best = fmt
    return best


def slot_team(fmt, slot, seeds, winners, seed_of):
    """Who fills a bracket slot, or None if not known yet. seeds: team ids by seed (seed 1 first);
    winners: {game id: winner}; seed_of: {team: seed}. A "pick" slot (reseeded brackets) is the k-th
    best seed among the teams its pool holds, known once all of them are."""
    if slot[0] == "seed":
        return seeds[slot[1] - 1] if slot[1] <= len(seeds) else None
    if slot[0] == "winner":
        return winners.get(slot[1])
    pool = [slot_team(fmt, s, seeds, winners, seed_of) for s in fmt["pools"][slot[1]]]
    if any(t is None for t in pool):
        return None
    return sorted(pool, key=lambda t: seed_of.get(t, 99))[slot[2] - 1]


def slot_from(slot):
    """The game a slot is drawn coming from in the bracket picture (None for a seed)."""
    if slot[0] == "winner":
        return slot[1]
    if slot[0] == "pick":
        return slot[3]
    return None


def pick_label(fmt, slot):
    """Plain words for a reseeded slot, e.g. 'Lowest seed left'."""
    n = len(fmt["pools"][slot[1]])
    k = slot[2]
    return ("Highest seed left" if k == 1 else "Lowest seed left" if k == n
            else "2nd-highest seed left" if k == 2 else "2nd-lowest seed left" if k == n - 1 else f"No. {k} seed left")


def entry_round(fmt, seed):
    """Round number in which a seed plays its first game."""
    for _, rnd, top, bottom in fmt["games"]:
        if ("seed", seed) in (top, bottom):
            return rnd
    return None


def milestones(fmt, n_teams):
    """What a team can clinch or lose in this conference, best first: the #1 seed, each group of seeds with
    a bye, and a tournament spot when not everyone gets in. Read from the bracket, so every conference has
    its own. n_teams = teams that can be seeded (leave out any barred from the conference tournament).
    Each is a dict: key; n (the worst seed that has it); words (Posting page flags, finishes "clinched ..." /
    "can no longer get ..."); tag (short, finishes "Clinched ..."); label (team page tile); short (table column)."""
    out = [{"key": "seed1", "n": 1, "words": "the #1 seed", "tag": "the #1 seed", "label": "#1 seed", "short": "#1 seed"}]
    if not fmt:
        return out
    entry = {s: entry_round(fmt, s) for s in range(1, fmt["teams"] + 1)}
    tiers = {}
    for rnd in sorted({r for r in entry.values() if r}, reverse=True):
        n = max(s for s, r in entry.items() if r is not None and r >= rnd)
        tiers.setdefault(n, rnd)
    for n in sorted(tiers):
        if n > 1:
            to = fmt["round_names"][tiers[n]].lower()
            skips = fmt["round_names"][0] == "Play-in" and tiers[n] == 1     # past the play-in, but not a real bye
            out.append({"key": f"bye{n}", "n": n,
                        "words": f"a top-{n} seed ({'skips the play-in' if skips else 'bye to the ' + to})",
                        "tag": f"a top-{n} seed (no play-in)" if skips else f"a bye to the {to}",
                        "label": f"Top {n} ({'no play-in' if skips else 'bye to ' + to})", "short": f"Top {n}"})
    if fmt["teams"] < n_teams:
        out.append({"key": "tourney", "n": fmt["teams"], "words": "a spot in the conference tournament",
                    "tag": "a conference tournament spot", "label": f"Makes tournament (top {fmt['teams']})",
                    "short": "Makes tourney"})
    return out


def seed_note(fmt, seed):
    """Plain-English bye description for a seed, e.g. 'Bye to the quarterfinals'."""
    if fmt is None:
        return ""
    if seed > fmt["teams"]:
        return "Does not qualify"
    rnd = entry_round(fmt, seed)
    if rnd is None:
        return ""
    if fmt["round_names"][0] == "Play-in":     # the Horizon: only 10 v 11 play in; nobody else has a bye
        return "Plays in the play-in" if rnd == 0 else "Plays in the first round"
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
        # Atlantic 10: head-to-head, then record vs the standings top down (a tied group taken together),
        # winning percentage even with unequal games; whenever a step leaves two or more still tied,
        # they start over. Last resort: a coin toss (two teams) or drawing lots (three or more).
        "3": {"restart_always": True, "use_d1": False, "last_resort": "draw"},
        # Mountain West: head-to-head (combined record among the tied teams), then record vs the standings
        # top down, then NCAA NET. Teams split off by head-to-head start over; a group cut to two uses the
        # two-team steps from head-to-head.
        "44": {"h2h_restart": True, "restart_when_two_remain": True, "use_d1": False, "last_resort": "net"},
        # WCC: head-to-head, then record vs the top-seeded team not in the tie and on down (one team at a
        # time), then NCAA NET (after the last regular-season games).
        "29": {"h2h_restart": True, "restart_when_two_remain": True, "use_d1": False, "seed_walk": True,
               "last_resort": "net"},
        # American: head-to-head (mini-conference, winning pct even with unequal games), then record vs
        # the team or tied group at each spot top down with the handbook's unequal-games rules
        # (unequal_games), going back to the top with plain winning pct if nothing breaks it; after any
        # split each group still tied starts over. Last resort: a coin flip.
        "62": {"restart_always": True, "use_d1": False, "unequal_games": True, "last_resort": "draw"},
        # Pac-12 (as reported, not yet official): head-to-head (mini round-robin, restarting on a partial
        # split), record vs the highest-placed teams down through No. 9, conference road record, NCAA NET,
        # then a commissioner coin flip.
        "21": {"restart_always": True, "restart_when_two_remain": True, "use_d1": False, "road_steps": True,
               "road_walk": False, "last_resort": "net"},
        # Conference USA (as applied in 2024 and 2026): head-to-head among the tied teams, then record vs
        # the standings top down one team at a time, then NCAA NET (RPI before the NET existed).
        "11": {"restart_always": True, "use_d1": False, "seed_walk": True, "last_resort": "net"},
        # Missouri Valley: head-to-head (a mini round-robin for three or more), then straight to the NCAA
        # NET; no walk down the standings. A mini round-robin only counts when every tied team played the
        # others equally (even_pool); otherwise a team that played them all twice and swept is pulled out
        # on top (winless: on the bottom), and the rest go by NET. Two left = the two-team steps.
        "18": {"restart_always": True, "use_d1": False, "no_walk": True, "even_pool": True,
               "last_resort": "net"},
        # MAC: head-to-head (combined record among three or more), then winning pct vs the standings top
        # down counting only opponents every tied team played, then a coin flip. A group cut to two starts
        # over at head-to-head.
        "14": {"h2h_restart": True, "restart_when_two_remain": True, "use_d1": False, "last_resort": "draw"},
        # Sun Belt: head-to-head, then record vs the standings top down (a tied group taken together), then
        # a coin toss / drawing. With three or more tied, the steps only settle the highest seed; it's
        # removed and the rest start over (one_at_a_time). As applied in 2026, head-to-head is skipped
        # when two of the tied teams never met (h2h_all_pairs), and a standings team that one of them
        # never played is skipped.
        "27": {"restart_always": True, "use_d1": False, "one_at_a_time": True, "h2h_all_pairs": True,
               "last_resort": "draw"},
        # Big West: head-to-head (record among three or more; whoever's ahead moves up and the rest start
        # over), then record vs the highest-seeded common opponent that every tied team played equally
        # often (one team at a time, equal_games_stop), then road winning percentage, then a coin toss.
        "9": {"restart_always": True, "use_d1": False, "seed_walk": True, "equal_games_stop": True,
              "road_steps": True, "road_walk": False, "last_resort": "draw"},
        # SoCon (as applied; Wikipedia's 2022 page): head-to-head, then record vs the standings from the top
        # down one team at a time (2026: Mercer dropped on its record vs Western Carolina, then Wofford and
        # Samford started over), then the NCAA NET.
        # Lower tied groups are split by their own head-to-head first (below_h2h: Western Carolina 2-0 vs
        # Furman counted as its own stop).
        "24": {"restart_always": True, "use_d1": False, "seed_walk": True, "below_h2h": True,
               "last_resort": "net"},
        # CAA: head-to-head (a mini-conference for three or more; once a team is set at the top or bottom
        # the rest start over), then record vs the highest-placed teams down the standings (a tied group
        # taken together), then the NCAA NET.
        "10": {"restart_always": True, "use_d1": False, "last_resort": "net"},
        # Ivy League: record among the tied teams, then record vs the highest-seeded team outside the tie
        # and on down (a tied group taken together); any teams still level go back to the procedure for
        # their number. Then the NCAA NET, then a drawing.
        "12": {"restart_always": True, "use_d1": False, "last_resort": "net"},
        # Southland: head-to-head (combined record among three or more), then record vs the standings top
        # down (tied positions count as one); a group cut to two starts over at head-to-head. Then the NCAA
        # NET (the 2013 rules say RPI; Taylor: use the NET), then a coin flip.
        "25": {"restart_always": True, "use_d1": False, "last_resort": "net"},
        # Summit: head-to-head, then winning pct vs the standings from No. 1 down, then the NCAA NET, then
        # a coin flip.
        "49": {"restart_always": True, "use_d1": False, "last_resort": "net"},
        # Big Sky: head-to-head (collective among three or more), then winning pct vs the standings top
        # down (a tied group taken together), dropping teams that fall behind; two left start over. Then the
        # NCAA NET (the 2014-15 rules say RPI), then a coin toss.
        "5": {"restart_always": True, "use_d1": False, "last_resort": "net"},
        # UAC (as reported, not yet official; held as provisional): head-to-head (a mini-conference for three
        # or more, starting over on a partial split), then record vs the standings from No. 1 down through
        # No. 9, then the NCAA NET, then a commissioner's drawing.
        "30": {"restart_always": True, "use_d1": False, "last_resort": "net"},
        # ASUN: head-to-head, then winning pct vs the standings from the top down, then the NCAA NET (the day
        # after the regular season). 2026: Bellarmine and Jacksonville, left level after a four-way split,
        # started over at head-to-head.
        "46": {"restart_always": True, "use_d1": False, "last_resort": "net"},
        # Big South: head-to-head (combined record for three or more), then winning pct vs the standings top
        # down (a tied group taken together; 1-0 equals 2-0); after any split the rest start over (two left =
        # the two-team steps). Then the NCAA NET (the rules say RPI).
        "6": {"restart_always": True, "use_d1": False, "last_resort": "net"},
        # OVC: head-to-head (composite record for three or more; a pair left level uses the two-team steps),
        # then winning pct vs the highest-seeded common opponent on down (tied groups taken together; 1-0
        # equals 2-0), then a coin toss.
        "20": {"restart_always": True, "use_d1": False, "last_resort": "draw"},
        # Patriot League: head-to-head, then record vs the standings from the top seed down, one team at a
        # time (2026: Loyola over Lafayette and Army over Holy Cross on their records vs No. 2 Lehigh), then
        # the NCAA NET (the day after the regular season).
        "22": {"restart_always": True, "use_d1": False, "seed_walk": True, "last_resort": "net"},
        # Horizon League: head-to-head (combined record for three or more), then record vs the standings top
        # down (tied lower positions count as one), until two are left (they go back to head-to-head), then
        # the NCAA NET (first report after the regular season).
        "45": {"h2h_restart": True, "restart_when_two_remain": True, "use_d1": False, "last_resort": "net"},
        # NEC: head-to-head (winning pct among three or more; a single best team takes the top spot and the
        # rest start over, two left use the two-team steps), then record vs the standings top down, then the
        # NCAA NET at the end of the regular season. 2026: Stonehill, FDU, Wagner on their records vs the
        # tied group of Mercyhurst and Le Moyne.
        "19": {"restart_always": True, "use_d1": False, "last_resort": "net"},
        # MAAC: head-to-head (a mini-conference for three or more; ties left start over), then record vs
        # the standings top down (tied groups as one unit), then a coin toss.
        "13": {"restart_always": True, "use_d1": False, "last_resort": "draw"},
        # America East: head-to-head, then record vs the standings top down (2026: Bryant over New Hampshire
        # on their records vs UMBC), then the NCAA NET (2025: UMass Lowell over New Hampshire).
        "1": {"restart_always": True, "use_d1": False, "last_resort": "net"},
        # SWAC: record among the tied teams, then point differential among those still level, then record
        # vs the highest seed down, then a coin toss; with three or more, only the top spot is settled
        # before the rest start over (2026: Texas Southern, then Alabama A&M, then Arkansas-Pine Bluff on
        # +18 vs Jackson State).
        "26": {"restart_always": True, "one_at_a_time": True, "h2h_margin": True, "use_d1": False,
               "last_resort": "draw"},
        # MEAC: head-to-head (a mini-conference for three or more, starting over after a partial split),
        # then record vs the standings top down, then the NCAA NET, then a drawing.
        "16": {"restart_always": True, "use_d1": False, "last_resort": "net"},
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
        "3": "head-to-head, then record against the standings from the top down (a tied group counts as one), "
             "starting over whenever a step leaves teams tied, then a coin toss (a drawing when three or more "
             "teams are still tied)",
        "44": "head-to-head, then record against the standings from the top down, then the NCAA NET",
        "29": "head-to-head, then record against the top-seeded team not in the tie and on down the standings, "
              "then the NCAA NET",
        "62": "head-to-head, then record against the standings from the top down (with the conference's rules "
              "for unequal numbers of games, all the way to the bottom of the standings), starting over "
              "whenever a step splits the group, then a coin flip",
        "21": "head-to-head, then record against the standings from the top down, then conference road "
              "record, then the NCAA NET, then a coin flip",
        "11": "head-to-head, then record against the standings from the top down, one team at a time, then "
              "the NCAA NET",
        "18": "head-to-head (a mini round-robin for three or more, when they all played each other equally), "
              "then the NCAA NET",
        "14": "head-to-head, then winning percentage against the standings from the top down (opponents every "
              "tied team played), then a coin flip",
        "27": "head-to-head, then record against the standings from the top down, then a coin toss or drawing; "
              "with three or more tied, only the top spot is settled before the rest start over",
        "9": "head-to-head, then record against the highest-seeded common opponent and on down, then road "
             "winning percentage, then a coin toss",
        "24": "head-to-head, then record against the standings from the top down, one team at a time, then "
              "the NCAA NET",
        "10": "head-to-head (a mini-conference for three or more), then record against the highest-placed "
              "teams on down the standings, starting over whenever a step splits the group, then the NCAA NET",
        "12": "record against the other tied teams, then record against the highest-seeded team outside the "
              "tie and on down the standings, starting over whenever a step splits the group, then the NCAA "
              "NET, then a drawing",
        "25": "head-to-head, then record against the standings from the top down (two teams left start over), "
              "then the NCAA NET, then a coin flip",
        "49": "head-to-head, then record against the standings from the top down, then the NCAA NET, then a "
              "coin flip",
        "5": "head-to-head, then record against the standings from the top down (two teams left start over), "
             "then the NCAA NET, then a coin toss",
        "30": "head-to-head (combined record among three or more), then record against the standings from the "
              "top down, starting over whenever a step splits the group, then the NCAA NET, then a drawing",
        "46": "head-to-head, then winning percentage against the standings from the top down, starting over "
              "whenever a step splits the group, then the NCAA NET",
        "6": "head-to-head, then winning percentage against the standings from the top down (a tied group "
             "counts as one; 1-0 equals 2-0), starting over whenever a step splits the group, then the NCAA NET",
        "20": "head-to-head, then winning percentage against the highest-seeded common opponent and on down "
              "(a tied group counts as one; 1-0 equals 2-0), then a coin toss",
        "22": "head-to-head, then record against the standings from the top seed down, one team at a time, then "
              "the NCAA NET",
        "19": "head-to-head (winning percentage among three or more), then record against the standings from "
              "the top down, starting over whenever a step splits the group, then the NCAA NET",
        "13": "head-to-head (a mini-conference for three or more), then record against the standings from the "
              "top down (a tied group counts as one), starting over whenever a step splits the group, then a "
              "coin toss",
        "1": "head-to-head, then record against the standings from the top down, starting over whenever a step "
             "splits the group, then the NCAA NET",
        "26": "head-to-head, then point differential in those games, then record against the highest seed and "
              "on down, then a coin toss; with three or more tied, only the top spot is settled before the "
              "rest start over (point differential counts once all those games are played)",
        "16": "head-to-head (a mini-conference for three or more), then record against the standings from the "
              "top down, starting over whenever a step splits the group, then the NCAA NET, then a drawing",
        "45": "head-to-head, then record against the standings from the top down (a tied group counts as one; "
              "two teams left start over), then the NCAA NET",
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
