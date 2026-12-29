"""Checks what each kind of run does on a regular day, a tournament day and in the offseason.

Run: python tests/schedule_check.py   (no downloads; nothing in data/ is changed)
"""

import os
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import update_data as u  # noqa: E402


def outcome(when, tournament, **env):
    """"skip", or "update"/"update+schedule" (with the full schedule re-download)."""
    result = {}

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime.fromisoformat(when).replace(tzinfo=u.ZoneInfo("America/Chicago")).astimezone(tz)

    def fake_update(key, sport, *, schedule_refresh, **_):
        result["did"] = "update+schedule" if schedule_refresh else "update"
        return False, []

    u.datetime = Clock
    u.update_sport = fake_update
    u.tournament_day = lambda *a: tournament
    u.heartbeat = lambda *a: None
    u.write_output = lambda **v: result.update(v)
    u.storage.save_run_summary = lambda s: None
    for k in ("GITHUB_EVENT_NAME", "SCHEDULE", "TIMER", "FULL_REFRESH"):
        os.environ[k] = env.get(k, "")
    u.main()
    assert (result["skip"] == "true") == ("did" not in result)
    return result.get("did", "skip")


HOURLY = {"GITHUB_EVENT_NAME": "schedule", "SCHEDULE": "17 * * * *"}
QUICK = {"GITHUB_EVENT_NAME": "schedule", "SCHEDULE": u.QUICK_SCHEDULE}
TIMER = {"GITHUB_EVENT_NAME": "workflow_dispatch", "TIMER": "true", "FULL_REFRESH": "false"}
BUTTON = {"GITHUB_EVENT_NAME": "workflow_dispatch", "TIMER": "false", "FULL_REFRESH": "false"}

DAYS = [("regular day", "2027-01-12", False), ("tournament day", "2027-03-10", True),
        ("offseason Monday", "2027-07-12", False), ("offseason Tuesday", "2027-07-13", False)]

if __name__ == "__main__":
    for name, day, tourney in DAYS:
        for hour in range(24):
            github = [outcome(f"{day}T{hour:02}:17", tourney, **HOURLY)] + \
                     [outcome(f"{day}T{hour:02}:{m}", tourney, **QUICK) for m in (32, 47, 58)]
            for late in (0, 9):     # on time, and nine minutes late
                timer = [outcome(f"{day}T{hour:02}:{m + late:02}", tourney, **TIMER) for m in (5, 20, 35, 50)]
                assert timer == github, (name, hour, late, timer, github)
        print(f"{name}: the outside timer matches GitHub's schedule; at noon it does",
              [outcome(f"{day}T12:{m:02}", tourney, **TIMER) for m in (5, 20, 35, 50)],
              "and at 5 AM", [outcome(f"{day}T05:{m:02}", tourney, **TIMER) for m in (5, 20, 35, 50)])
    # The Run workflow button works as before, at any minute
    assert outcome("2027-01-12T12:40", False, **BUTTON) == "update"
    assert outcome("2027-07-13T12:40", False, **BUTTON) == "update+schedule"
    print("Run workflow button: unchanged")
