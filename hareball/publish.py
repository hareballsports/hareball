"""When a season's ratings go public, worked out from the rule in config.py."""

from datetime import date, timedelta

from . import seasons

WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


def publish_date(sport, season):
    rcfg = sport["ratings"]
    override = rcfg.get("publish_overrides", {}).get(season) or rcfg.get("publish_overrides", {}).get(str(season))
    if override:
        return date.fromisoformat(override)
    rule = rcfg["publish"]
    start, end = seasons.window(sport, season)
    # the rule's month falls in the season's first calendar year if it's on/after the start month
    year = start.year if rule["month"] >= start.month else end.year
    if rule["rule"] == "fixed":
        return date(year, rule["month"], rule["day"])
    if rule["rule"] == "nth_weekday":
        target = WEEKDAYS.index(rule["weekday"].lower())
        d = date(year, rule["month"], 1)
        d += timedelta(days=(target - d.weekday()) % 7)
        return d + timedelta(weeks=rule.get("n", 1) - 1)
    raise ValueError(f"unknown publish rule: {rule}")


def is_published(sport, season, today):
    return today >= publish_date(sport, season)
