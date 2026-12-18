"""Step 7 of each run: refresh the Status tab in the Google Sheet.

The Sheet keeps only two tabs:
  - Overrides: rows you type (count a game in the conference standings or leave it out, the
    Final Four pairing, NIT/Crown/CBI brackets); created once, never overwritten.
  - Status: when data last updated and what the last run did (rewritten every run).
All data lives in the repository's data/ folder; the Sheet is no longer a mirror of it.
Any other tab is removed.
"""

import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hareball import config, sheets, storage  # noqa: E402

KEEP_TABS = {"Overrides", "Status"}


def main():
    now = datetime.now(ZoneInfo(config.TIMEZONE))
    summary = storage.load_run_summary()
    sports = {k: s for k, s in config.SPORTS.items() if s.get("enabled")}

    # Group sports by which Google Sheet they live in
    by_sheet = {}
    for key, sport in sports.items():
        by_sheet.setdefault(sport["sheet_env"], []).append((key, sport))

    for env_name, members in by_sheet.items():
        sheet = sheets.open_sheet(env_name)
        # The Sheet keeps only two tabs: Overrides (you type) and Status (the bot writes).
        sheets.ensure_table(sheet, "Overrides", ["sport", "game_id", "field", "value", "notes"])

        # Status tab: always refreshed, so you can see the job is alive
        status = [["Sheet last updated", now.strftime("%Y-%m-%d %I:%M %p %Z")]]
        if summary:
            status.append(["Data last downloaded", summary.get("last_run", "")])
            for key, sport in members:
                info = (summary.get("sports") or {}).get(key)
                if not info:
                    status.append([f"{sport['label']} this run", "not checked (offseason hour)"])
                    continue
                status.append([f"{sport['label']} run type", info["run_type"]])
                status.append([f"{sport['label']} anything changed", "TRUE" if info["changed"] else "FALSE"])
                status += info["report"]
            rsum = storage.load_json_run("ratings_summary.json") or {}
            for r in rsum.values():
                if r["sport"] not in dict(members):
                    continue
                L = config.SPORTS[r["sport"]]["label"]
                status.append([f"{L} {r['season']} ratings public",
                               f"{'yes' if r['published'] else 'not yet'} (from {r['publish_date']})"])
                if r.get("live_games"):
                    status.append([f"{L} {r['season']} live predictions: winners picked",
                                   f"{r['live_winner_pct']}% of {r['live_games']} (avg miss {r['live_avg_miss']} pts)"])
                if r.get("recalculated_games"):
                    status.append([f"{L} {r['season']} recalculated predictions: winners picked",
                                   f"{r['recalculated_winner_pct']}% of {r['recalculated_games']} (avg miss {r['recalculated_avg_miss']} pts)"])
            status += storage.load_json_run("brackets_status.json") or []
            checks = storage.load_json_run("standings_checks.json") or {}
            for c in checks.values():
                if c["sport"] in dict(members):
                    status.append([f"{config.SPORTS[c['sport']]['label']} {c['label']} official seeds matched",
                                   f"{c['matches']} of {c['total']}"])
        else:
            status.append(["Data step", "did not finish this run; see the run log on GitHub"])
        sheets.write_values(sheet, "Status", sheets.to_values(["item", "value"], status))

        # Remove every other tab (the old data mirror, NET Ranks, Settings, Posting). Google Sheets'
        # version history still has them if they're ever needed.
        for ws in sheet.worksheets():
            if ws.title not in KEEP_TABS:
                print(f"Removing tab: {ws.title}")
                sheet.del_worksheet(ws)
    print("Sheet updated.")


if __name__ == "__main__":
    main()
