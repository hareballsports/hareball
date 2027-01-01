# Hareball

College sports by the numbers. Starting with men's college basketball: ratings for every Division I team and a page for every conference.

**The plain-English guide** (how it all fits together, how the numbers work, step-by-step recipes,
settings and troubleshooting) is the [Hareball Guide](https://claude.ai/artifact/HhAAsKZ4wicezwny33pNu2).
This README is the short version.

## In one minute

- Every morning at 5 AM Central, and every 15 minutes during games when there's a new result, a GitHub Actions job downloads games from ESPN, reads the tabs you type into in the
  Google Sheet (Overrides), rebuilds ratings, predictions, standings and every conference's outlook,
  saves them in `data/`, refreshes the Sheet's Status tab, and republishes the website.
- The Sheet has just two tabs: **Overrides** (you type, rarely needed) and **Status** (the bot writes).
  All the data lives in `data/`.
- You never need to run anything. You step in to merge a pull request, or check a failed run
  under **Actions**.
- Every Python file and web page starts with a short note saying what it does.

## How the data job works

A GitHub Actions job (`.github/workflows/update-data.yml`) starts every 15 minutes, all year. An outside timer
(cron-job.org) starts it at :05, :20, :35 and :50 with the `timer` box ticked, because GitHub often skips its own
scheduled starts; GitHub's schedule stays on as a backup. The timer's GitHub key expires each fall and must be renewed.

1. **`scripts/update_data.py`** decides what to do and downloads data from ESPN into `data/`:
   - **5 AM Central, every day in season:** the whole current-season schedule and the team list, then a full update.
     If it is missed or fails, the next start does it (`data/run_state.json` keeps track).
   - **During games:** looks for new results from the first tip until every game is final with its box score saved,
     and updates only when something changed. Selection Sunday evening it also looks for the brackets.
   - **Any other time in season:** stops within seconds (once an hour it re-publishes the site if a publish failed).
   - **Offseason:** nothing, except a full check every Monday at 5 AM.
   - Box scores for finished Division I vs Division I games, a batch per run until caught up.
2. **`scripts/pull_inputs.py`** copies the Sheet's Overrides tab into `data/inputs/`.
   Then **`scripts/save_brackets.py`** saves any NIT/Crown/CBI bracket typed there (see below).
3. **`scripts/build_standings.py`** rebuilds every conference's standings with its tiebreakers, the daily
   standings history, the projected tournament bracket, and checks past seasons against the official seeds.
4. **`scripts/build_ratings.py`** fits the ratings model, saves the daily ratings snapshot, and
   updates game predictions (locked at tip-off, never changed afterwards).
5. **`scripts/simulate_season.py`** works out each conference's outlook (`hareball/outlook.py`): with 20 or fewer
   conference games left it checks every possible outcome (exact odds, certain clinch marks, and the full
   scenario list at 10 or fewer); before that it plays out 10,000 simulated seasons. Each finish's
   tournament is worked out exactly (once its bracket is added). Saved as `outlook_conf<id>.json`. A conference is
   skipped when nothing that matters changed since the last run (no game played, win chances moved less than 1 point),
   so all 32 together take about a minute.
6. The job saves any changed files in `data/` back to this repository.
7. **`scripts/sync_sheet.py`** refreshes the Sheet's Status tab (last update, what the run did) and removes any other tab except Overrides.
8. **The website** is rebuilt and published (`.github/workflows/deploy-site.yml`): **`scripts/build_site.py`**
   turns `data/` into small JSON files under `site/data/`, and the `site/` folder goes to GitHub Pages.
   It also publishes on its own whenever the website code changes.

Seasons are worked out from the date (`hareball/seasons.py`), so a new season starts on its own.

## Files

| Path | What it is |
|---|---|
| `hareball/config.py` | Settings: sports, seasons kept, timing |
| `hareball/seasons.py` | Season dates and labels from the calendar |
| `hareball/espn.py` | Downloads and tidies ESPN data |
| `hareball/storage.py` | Reads and writes the CSV files in `data/` |
| `hareball/sheets.py` | Opens the Google Sheet and writes the Status tab |
| `hareball/standings.py` | Standings and the official tiebreaker procedure |
| `hareball/model.py` | The ratings model (adjusted efficiency, tempo, predictions) |
| `hareball/publish.py` | When ratings go public each season |
| `hareball/simulate.py` | Inputs for the outlook: played games, remaining games and their win chances |
| `hareball/outlook.py` | Finish odds, tournament odds, clinch marks, paths and the final-scenarios list |
| `tests/schedule_check.py` | Checks when updates happen: mornings, during games, days off, Selection Sunday, the offseason, and after a missed or failed run |
| `tests/outlook_check.py` | Checks that clinch and elimination marks are never wrong, day by day through 2025-26 |
| `site/assets/standings.js` | The tiebreakers again, in JavaScript, for the scenario generator (kept identical to `standings.py`) |
| `tests/standings_check.py` | Checks that `standings.js` and `standings.py` agree on thousands of random seasons (needs Node) |
| `hareball/formats.py` | Tournament brackets, which conferences have official tiebreakers coded, official seeds for testing, tiebreaker reading options |
| `hareball/conferences.py` | Conference names, page addresses (`conference.html?c=big-ten`) and what each page can show |
| `data/<sport>/<season>/games.csv` | Every game: schedule, status and scores |
| `data/<sport>/<season>/team_box.csv` | One row per team per game: box score stats |
| `data/<sport>/<season>/bracket_<nit/crown/cbi>.json` | NIT, Crown or CBI bracket typed in the Overrides tab, saved once every name matched |
| `hareball/bracket_input.py` | Reads typed NIT/Crown/CBI brackets and matches team names |
| `scripts/save_brackets.py` | Saves typed brackets each run and reports problems to the Status tab |
| `tests/brackets_check.py` | Checks typed brackets against 2025-26 (name matching, every finished game placed, odds add up) |
| `data/<sport>/<season>/ncaa_bracket.json` | NCAA Tournament bracket order from ESPN (which regions meet in the Final Four), saved once a season |
| `data/<sport>/teams.csv` | Team list with conference and colors |
| `data/<sport>/<season>/standings_conf<id>.csv` | Standings today (or final), with tiebreaker notes |
| `data/<sport>/<season>/standings_history_conf<id>.csv` | Standings as of every day of the season |
| `data/<sport>/<season>/bracket_conf<id>.csv` | Tournament bracket if the season ended today |
| `data/<sport>/<season>/outlook_conf<id>.json` | Outlook: odds for each finishing spot and tournament round, clinch marks, paths |
| `data/mbb/2026/outlook_preview_conf7.json` | The late-season preview (2025-26 as of Mar. 5), shown at `conference.html?c=big-ten&preview=1` |
| `data/<sport>/<season>/ratings.csv` | Latest ratings for every Division I team |
| `data/<sport>/<season>/ratings_history/<date>.csv` | Ratings as of the end of each day (frozen next morning) |
| `data/<sport>/<season>/predictions/<date>.csv` | Each game's prediction (locked at tip-off) and result |
| `data/<sport>/<season>/top_games/<date>.csv` | Today's Top Games for the Posting page, picked once at the first run after 5 AM Central and never changed |
| `hareball/posting.py` | Posting page rules: Watch Score, Top Games lock, upset limits (25% Upset Alert, under 10% Stunner, loser top 100 or AP ranked) |
| `hareball/flags.py` | Posting page "Conferences to watch" flags: saves each day's clinches/eliminations (`data/<sport>/<season>/watch_log.csv`) and title odds (`title_odds.csv`, last 8 days) after the outlooks run; Title Clinched is its own flag; Title Swing = 20+ points since yesterday |
| `hareball/post_schedule.py` | Posting page weekly schedule: each high major's day, and Mid-Major Monday (top five mid-majors by average rating plus the closest title race among the rest), saved once on Monday morning to `data/<sport>/<season>/mid_major_monday.csv` |
| `site/assets/posts.js` | Draws each social graphic and turns it into a 1080×1350 PNG in the browser |
| `site/assets/team-post.js` | Team posts: a team page's posting mode (`team.html?id=<id>&post=1`, unlisted, opened from the Posting page's "Make a team post" box). Every stat's wording for the graphic and caption is in this file, plus the list sizes (top or bottom 10, 15, 20, 25, 50) |
| `hareball/titles.py` | Posting page title clinch banners: the day and game that clinched it, the teams still in the race (share) or the champion's conference schedule (outright) |
| `tests/posting_check.py` | Checks the title clinch banners against 2025-26, the team posts' national lists, Watch Score, upset labels, that the Top Games list locks once each morning, the Conferences to watch flags, and the 2025-26 Big Ten and A-10 brackets and champions |
| `data/inputs/` | A copy of the Sheet's Overrides tab |
| `site/` | The website: `index.html` (Rankings), `conferences.html` (every conference: strength boxplot and cards), `conference.html` (one page per conference, `?c=`; the old `bigten.html` sends visitors there), `games.html`, `guide.html`, `team.html` (one page per team, `?id=`), `track.html` (prediction track record), `postseason.html` (NCAA Tournament, NIT, Crown, CBI; in the menu from Selection Sunday), `posting.html` (unlisted, not in the menu: ready-made social posts with Download image + Copy caption, a Conferences to watch row with Posted/Skip marks saved in the browser (unmarked flags carry forward 3 days), the conference tournament Bracket and Ticket Punched graphics, and the title clinch banners (share, co-champions, outright); rules in `hareball/posting.py` and `hareball/flags.py`), plus `assets/` |
| `scripts/site_teams.py` | Team page data (stats, four factors, schedule, rank history), every stat's national order for the team posts (`stat_ranks.json`), and the prediction track record |
| `scripts/build_site.py` | Builds the website's data files (`site/data/`, never saved to the repository) |

## Common changes

- **Change which conferences count as High Major:** the `high_major` list in `hareball/config.py` (ESPN conference ids).
- **Add a conference's official tiebreakers or tournament bracket:** see "Conference rules" in the Hareball Guide.
  Until then its page uses stand-in tiebreakers (the Big Ten's steps, labelled as such) and has no Bracket tab.

- **Clinch tags and flags:** each conference's own (the #1 seed, its byes, and a tournament spot when not everyone
  gets in), read from its bracket by `milestones` in `hareball/formats.py`. A new bracket changes them automatically.
- **Keep more past seasons for testing:** raise `HISTORY_SEASONS` in `hareball/config.py`.
- **Re-download everything:** Actions → Update data → Run workflow → tick "Full refresh".
- **Change ratings settings or the publish date:** the `ratings` section in `hareball/config.py`.
- **Add a sport:** add an entry to `SPORTS` in `hareball/config.py`.
- **Count a game in the standings, or leave one out:** a row in the Sheet's Overrides tab
  (`field` = `conference_game`, `value` = TRUE or FALSE).
- **Make the Postseason page appear right after the bracket reveal:** Actions → Update data → Run workflow
  (otherwise the 15-minute looks that evening find it).
- **Which regions meet in the Final Four:** automatic. The first run after Selection Sunday reads it from ESPN's
  bracket page and saves it to `data/<sport>/<season>/ncaa_bracket.json`; it never checks that page again that
  season. If the Actions log says "NCAA bracket page not readable yet", it tries again next run. As a backup, a row
  in the Overrides tab with `field` = `final_four`, `value` like `East-South`, `game_id` left blank, does the same.
  With neither, Final and Champion odds average the three possible pairings. Once the Final Four games are set,
  ESPN's games take over. To read the page again (say ESPN fixed a mistake), delete that file.
- **Give the NIT, Crown or CBI a full bracket** (ESPN publishes none, so otherwise the page goes round by round):
  a row in the Overrides tab with `sport` = `mbb`, `game_id` blank, `field` = `bracket_nit` (or `bracket_crown`,
  `bracket_cbi`), and `value` = the teams from the top of the bracket to the bottom, separated by commas, with `bye`
  for an empty spot. ESPN's short name, full name, abbreviation (SFA) or team id all work; capitals, periods and
  St./State/Saint don't matter. Names only count if ESPN lists that team in the tournament's games, so enter it
  once ESPN shows the first-round games. If any name doesn't match exactly one team, nothing is saved and the
  Status tab says which name and suggests spellings; until a bracket is saved, the Status tab also lists every
  team in the tournament with the spellings that work. Once saved (`data/<sport>/<season>/bracket_<key>.json`)
  the row can be deleted; editing the row saves the new version. If a finished game ever doesn't fit the saved
  bracket, the page goes back to round by round.
- **Move or turn off the postseason preview:** change or delete `postseason_preview` in `hareball/config.py`
  (shown at `postseason.html?preview=1`).
- **Move or turn off the late-season preview:** change or delete `outlook_preview` in `hareball/config.py`;
  the next update rebuilds it.

## Secrets (Settings → Secrets and variables → Actions)

- `GOOGLE_CREDENTIALS`: the Google service account key (JSON)
- `SHEET_ID`: the Google Sheet's id

## Website (GitHub Pages)

One-time setup: **Settings → Pages → Build and deployment → Source: GitHub Actions**.
The site then lives at `https://<account>.github.io/<repository>/`.

- **Finished seasons** stay in the Rankings page's season picker for good, using that season's final `ratings.csv`.
- **Ratings go public** on the publish date in `hareball/config.py`; before that the site shows last season's final rankings.
- **Late games** (tip-off before 5 AM Central) are listed with the previous evening's games.
- **Publish by hand:** Actions → Publish website → Run workflow.
