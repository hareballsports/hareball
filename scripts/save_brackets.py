"""Step 2b of each run: save brackets typed in the Overrides tab (NIT, Crown, CBI).

ESPN gives no bracket for these tournaments, only each game once it's scheduled. A row in the
Overrides tab (field bracket_nit, bracket_crown or bracket_cbi; see hareball/bracket_input.py for
the format and how names are matched) fills that gap. When every name matches a team ESPN lists in
that tournament, the bracket is saved to data/<sport>/<season>/bracket_<key>.json and kept for good,
so the row can be deleted afterwards. Nothing is saved while any name is wrong; the Status tab says
what to fix. While a tournament has no saved bracket, the Status tab also lists its teams with the
spellings that work, to copy from.
"""

import csv
import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hareball import bracket_input, config, postseason, seasons, storage  # noqa: E402


def typed_rows(key):
    path = storage.INPUTS_DIR / "overrides.csv"
    out = {}
    if not path.exists():
        return out
    with path.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            field = (r.get("field") or "").strip().lower()
            if (r.get("sport") or key).strip().lower() == key and not (r.get("game_id") or "").strip() \
                    and field.startswith("bracket_") and field[8:] in bracket_input.KEYS:
                out[field[8:]] = (r.get("value") or "").strip()
    return out


def main():
    status = []
    today = datetime.now(ZoneInfo(config.TIMEZONE)).date()
    for key, sport in config.SPORTS.items():
        if not sport.get("enabled"):
            continue
        season = seasons.current_season(sport, today)
        games = storage.load_games(key, season)
        teams_info = storage.load_teams(key)
        typed = typed_rows(key)
        L = sport["label"]
        for tkey in bracket_input.KEYS:
            tname = next(t["name"] for t in postseason.TOURNAMENTS if t["key"] == tkey)
            rows = [g for g in games.values() if (postseason.tournament_of(g) or {}).get("key") == tkey
                    and g.get("on_schedule", True)]
            field = {}
            for g in rows:
                for s in ("home", "away"):
                    if postseason.real(g[f"{s}_id"]):
                        field[g[f"{s}_id"]] = g[f"{s}_team"]
            path = storage.sport_dir(key) / str(season) / f"bracket_{tkey}.json"
            saved = json.loads(path.read_text()) if path.exists() else None
            value = typed.get(tkey)
            label = f"{L} {tname} bracket"
            if value and not (saved and saved.get("typed") == value):
                if not field:
                    status.append([label, "waiting: ESPN doesn't list any of its games yet; will try again each run"])
                else:
                    slots, problems = bracket_input.match(value, field, teams_info)
                    if slots:
                        path.write_text(json.dumps({"season": season, "typed": value, "slots": slots,
                                                    "saved": datetime.now(ZoneInfo(config.TIMEZONE)).strftime("%Y-%m-%d %H:%M")},
                                                   indent=1) + "\n")
                        saved = json.loads(path.read_text())
                        status.append([label, f"saved ({sum(1 for s in slots if s)} teams). You can delete the Overrides row now."])
                        print(f"[{L}] Saved the {tname} bracket")
                    else:
                        for p in problems:
                            status.append([label + " NOT saved", p])
                        if saved:
                            status.append([label, "still using the version saved " + saved.get("saved", "")])
            elif saved:
                status.append([label, f"saved {saved.get('saved', '')}; the page shows this bracket"])
            # Names to copy from, until the bracket is saved
            if field and not saved:
                for tid, name in sorted(field.items(), key=lambda x: x[1]):
                    status.append([f"{L} {tname} team", " / ".join(bracket_input.spellings(tid, name, teams_info.get(tid)))])
    storage.RUN_DIR.mkdir(exist_ok=True)
    (storage.RUN_DIR / "brackets_status.json").write_text(json.dumps(status, indent=1), encoding="utf-8")
    for row in status:
        print(" - ".join(row))


if __name__ == "__main__":
    main()
