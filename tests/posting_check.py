"""Check the Posting page's data rules: Watch Score, upset labels and the once-a-morning Top Games lock.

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

from hareball import posting, storage  # noqa: E402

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

    for b in bad:
        print("FAIL:", b)
    print("OK" if not bad else f"{len(bad)} problem(s)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
