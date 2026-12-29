"""Settings for the Hareball data job.

You should rarely need to edit this file:
  - Seasons roll over on their own (worked out from today's date).
  - To keep more past seasons for testing, raise HISTORY_SEASONS.
  - To add a sport later, add an entry to SPORTS.
"""

SPORTS = {
    "mbb": {
        "label": "MBB",                      # short tag used in Sheet tab names and folders
        "name": "Men's college basketball",
        "enabled": True,
        "espn_path": "basketball/mens-college-basketball",
        "espn_groups": 50,                   # ESPN code for "all of Division I"
        # Season calendar as (month, day). The season is named by the year it ENDS (2027 = 2026-27).
        "season_start": (11, 1),
        "season_end": (4, 15),
        "season_named_by": "end_year",
        # Read the Final Four pairing from ESPN's NCAA Tournament bracket page, once a season
        "ncaa_bracket": True,
        # The high-major conferences (ESPN ids: ACC, Big East, Big Ten, Big 12, SEC). Used for the
        # Conferences page boxplot, the Rankings filter and the viewing guide's "For the Sickos" row.
        # To add one (say the Pac-12, id "21"), add its id here.
        "high_major": ["2", "4", "7", "8", "23"],
        # Shows the late-season features (exact odds, clinch marks, scenario table) on a past season
        # at conference.html?c=big-ten&preview=1 while the current season is too early for them.
        # "conferences" lists which conference pages get the preview. Remove to turn off.
        "outlook_preview": {"season": 2026, "as_of": "2026-03-05", "conferences": ["7"]},
        # Same idea for the Postseason page: postseason.html?preview=1 shows a past tournament
        # as it stood at the end of that day. Remove to turn off.
        "postseason_preview": {"season": 2026, "as_of": "2026-03-22"},
        "sheet_env": "SHEET_ID",             # which GitHub secret holds this sport's Google Sheet id
        "box_scores": True,
        "ratings": {
            # Model settings chosen by testing on 2025-26 (see the phase 4 results)
            "model": "additive",             # "additive" or "multiplicative"
            "half_life_days": None,          # recency weighting; None = every game counts equally
            "blowout_start": 20,             # margins past this many points count less...
            "blowout_rate": 0.5,             # ...at this share (1.0 = no dampening)
            "stabilizer": 0.0,               # pull toward average; 0 = none (testing showed it isn't needed)
            "conference_fade_k": None,       # non-conference fade for the conference rating; None = off
            "sigma": 11.5,                   # spread of real results around predicted margins (points)
            # When ratings go public each season. Rule types:
            #   {"rule": "fixed", "month": 12, "day": 1}                        every December 1
            #   {"rule": "nth_weekday", "month": 12, "weekday": "Sunday", "n": 1}  first Sunday of December
            "publish": {"rule": "fixed", "month": 12, "day": 1},
            "publish_overrides": {},         # one-off dates by season, e.g. {2028: "2027-12-08"}
            "provisional_games": 5,          # teams with fewer Division I games are marked provisional
            "prediction_days_ahead": None,   # how far ahead to predict games; None = the whole season
        },
    },
}

# How many finished seasons to keep collecting alongside the current one (used for testing models)
HISTORY_SEASONS = 1

# Daily updates run from this many days before the season starts until this many days after it ends.
# Outside that window the job only does one full check a week.
PRESEASON_LEAD_DAYS = 14
POSTSEASON_TAIL_DAYS = 3

# Local time zone, the hour of the daily morning update, and the offseason weekly check day
TIMEZONE = "America/Chicago"
DAILY_REFRESH_HOUR = 5
OFFSEASON_WEEKDAY = 0  # 0 = Monday

# ESPN's scoreboard "day" follows US Eastern time
ESPN_DAY_TIMEZONE = "America/New_York"

# Box scores to download per run; the first runs catch up on older games a batch at a time
BOX_SCORES_PER_RUN = 1500
MAX_BOX_ATTEMPTS = 8        # looks are 15 minutes apart, so about two hours

# Stop looking for a game's result this many hours after its tip (the next morning update catches it)
GAME_WATCH_HOURS = 7

# The website's address, used to notice when a publish failed
SITE_URL = "https://hareballsports.github.io/hareball"

# Pause between ESPN requests, in seconds
REQUEST_DELAY = 0.25

# GitHub pauses scheduled jobs after 60 days with no repository activity.
# The job saves a small "heartbeat" file at least this often so that never happens in the offseason.
HEARTBEAT_DAYS = 25
