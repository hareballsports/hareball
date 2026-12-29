"""Checks when the data job updates: mornings, during games, days off, Selection Sunday, the offseason,
and after a missed or failed update.

Run: python tests/schedule_check.py   (no downloads; nothing in data/ is changed)
"""

import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import update_data as u  # noqa: E402

TIMER = {"GITHUB_EVENT_NAME": "workflow_dispatch", "TIMER": "true", "FULL_REFRESH": "false"}
GITHUB = {"GITHUB_EVENT_NAME": "schedule"}
BUTTON = {"GITHUB_EVENT_NAME": "workflow_dispatch", "TIMER": "false", "FULL_REFRESH": "false"}


class World:
    """A pretend season: games that finish at set times, and the job's saved state."""

    def __init__(self, games=()):
        # each game: (tip, final, box score) as "YYYY-MM-DDTHH:MM"
        self.plan = {str(i): [datetime.fromisoformat(t) for t in g] for i, g in enumerate(games)}
        self.saved = {gid: self.row(gid, datetime(2000, 1, 1)) for gid in self.plan}
        self.boxed, self.state, self.summary = set(), {}, {}

    def row(self, gid, now):
        tip, final, _ = self.plan[gid]
        row = {f: "" for f in u.storage.GAME_FIELDS}
        row.update(game_id=gid, date_local=f"{tip:%Y-%m-%d}", time_local=f"{tip:%I:%M %p}".lstrip("0"),
                   status="Final" if now >= final else "In Progress" if now >= tip else "Scheduled",
                   completed=now >= final, on_schedule=True, home_d1=True, away_d1=True)
        return row

    def start(self, when, works=True, **env):
        """One start of the workflow. Returns what it did: "", "look", "update" or "morning"."""
        now, did = datetime.fromisoformat(when), {}

        class Clock(datetime):
            @classmethod
            def now(cls, tz=None):
                return now.replace(tzinfo=u.ZoneInfo("America/Chicago")).astimezone(tz)

        def fake_update(key, sport, *, schedule_refresh, check, **_):
            fresh = {gid: self.row(gid, now) for gid in self.plan}
            boxes = {gid for gid, (_, _, box) in self.plan.items() if now >= box}
            changed = any(u.real_change(self.saved[gid], fresh[gid]) for gid in fresh) or boxes != self.boxed
            if changed or not check:
                self.saved, self.boxed = fresh, boxes
            did["how"] = "morning" if schedule_refresh else "update"
            return changed, []

        u.datetime, u.update_sport = Clock, fake_update
        u.heartbeat, u.site_behind = (lambda *a: None), (lambda: False)
        u.write_output = lambda **v: did.update(v)
        st = u.storage
        st.load_games = lambda key, season: self.saved
        st.load_box = lambda key, season: [{"game_id": g} for g in self.boxed]
        st.load_state = lambda key: {"box_failures": {}}
        st.load_run_state, st.save_run_state = (lambda: dict(self.state)), (lambda s: setattr(self, "state", dict(s)))
        st.load_run_summary, st.save_run_summary = (lambda: self.summary), (lambda s: setattr(self, "summary", s))
        for k in ("GITHUB_EVENT_NAME", "TIMER", "FULL_REFRESH"):
            os.environ[k] = env.get(k, "")
        u.main()
        if did["skip"] == "true":
            return "look" if "how" in did else ""
        if works:
            u.finish()
        return did["how"]

    def day(self, date, **kw):
        """Every start of the outside timer in one day: {time: what it did}, quiet ones left out."""
        t, out = datetime.fromisoformat(f"{date}T00:05"), {}
        while f"{t:%Y-%m-%d}" == date:
            did = self.start(t.isoformat(), **(kw or TIMER))
            if did:
                out[f"{t:%H:%M}"] = did
            t += timedelta(minutes=15)
        return out


if __name__ == "__main__":
    import builtins
    say, builtins.print = print, lambda *a, **k: None      # hide the job's own messages

    def expect(name, got, want):
        assert got == want, f"{name}\n  got  {got}\n  want {want}"
        say("ok  " + name)

    w = World()
    expect("day without games: one update at 5:05 AM", w.day("2026-12-25"), {"05:05": "morning"})
    expect("same when GitHub's schedule starts it", World().day("2026-12-25", **GITHUB), {"05:05": "morning"})

    w = World([("2027-01-12T18:00", "2027-01-12T20:02", "2027-01-12T20:02"),
               ("2027-01-12T19:00", "2027-01-12T21:10", "2027-01-12T21:30")])
    expect("game day: looks from the first tip, updates only on a final or a new box score, then stops",
           w.day("2027-01-12"),
           {"05:05": "morning", "18:05": "look", "18:20": "look", "18:35": "look", "18:50": "look",
            "19:05": "look", "19:20": "look", "19:35": "look", "19:50": "look", "20:05": "update",
            "20:20": "look", "20:35": "look", "20:50": "look", "21:05": "look", "21:20": "update", "21:35": "update"})

    w = World([("2027-01-12T22:30", "2027-01-13T00:40", "2027-01-13T00:40")])
    w.day("2027-01-12")
    expect("a game that ends after midnight", {k: v for k, v in w.day("2027-01-13").items() if v != "look"},
           {"00:50": "update", "05:05": "morning"})

    w = World()
    expect("missed 5:05 start: the next one does the morning update",
           [w.start("2026-12-25T05:20", **TIMER), w.start("2026-12-25T05:35", **TIMER)], ["morning", ""])
    w = World()
    expect("nothing starts until 9:47 AM: the morning update happens then",
           w.start("2026-12-25T09:47", **GITHUB), "morning")

    w = World()
    expect("failed morning update: tried again at the next starts, then once an hour, until it works",
           [w.start(f"2026-12-25T{t}", works=t == "07:05", **TIMER) for t in
            ("05:05", "05:20", "05:35", "05:50", "06:05", "06:20", "07:05", "07:20")],
           ["morning", "morning", "morning", "", "morning", "", "morning", ""])

    w = World([("2027-01-12T18:00", "2027-01-12T20:02", "2027-01-12T20:02")])
    w.start("2027-01-12T05:05", **TIMER)
    expect("update that fails after a final: tried again even though nothing new came in",
           [w.start("2027-01-12T20:05", works=False, **TIMER), w.start("2027-01-12T20:20", **TIMER),
            w.start("2027-01-12T20:35", **TIMER)], ["update", "update", ""])

    w = World([("2027-01-12T18:00", "2028-01-01T00:00", "2028-01-01T00:00")])
    d = w.day("2027-01-12") | {"next " + k: v for k, v in w.day("2027-01-13").items()}
    expect("a game ESPN never finishes stops being watched after a few hours",
           [k for k, v in d.items() if v == "look"][-1], "next 00:50")

    w = World()
    d = w.day("2027-03-14")
    expect("Selection Sunday: looks for brackets from 4 PM to midnight",
           [d.pop("05:05"), min(d), max(d), len(d), set(d.values())], ["morning", "16:05", "23:50", 32, {"look"}])

    expect("offseason Monday: one full check", World().day("2027-07-12"), {"05:05": "morning"})
    expect("offseason Tuesday: nothing", World().day("2027-07-13"), {})

    w = World()
    w.start("2026-12-25T05:05", **TIMER)
    expect("Run workflow button: always updates", w.start("2026-12-25T12:40", **BUTTON), "update")
    expect("Run workflow button in the offseason: full check", World().start("2027-07-13T12:40", **BUTTON), "morning")
