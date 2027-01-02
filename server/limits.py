# -*- coding: utf-8 -*-
# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""What each level may use (limits.json, the one place for these figures), and when a day, a month or an hour begins anew."""
import datetime as dt, json, os, zoneinfo

THAI = dt.timezone(dt.timedelta(hours=7))
KINDS = ("read", "summary", "translate")


def load(path=os.path.join(os.path.dirname(os.path.abspath(__file__)), "limits.json")):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def span(each, now):
    """(name of the hour, day or month in Thailand, the second it ends)."""
    if each == "once":  # for each phone one time and never again
        return "once", 4102444800
    d = dt.datetime.fromtimestamp(now, THAI).replace(minute=0, second=0, microsecond=0)
    if each == "hour":
        return d.strftime("%Y-%m-%d %H"), int((d + dt.timedelta(hours=1)).timestamp())
    d = d.replace(hour=0)
    if each == "day":
        return d.strftime("%Y-%m-%d"), int((d + dt.timedelta(days=1)).timestamp())
    if each != "month":
        raise ValueError(f"no such span: {each}")
    return d.strftime("%Y-%m"), int((d.replace(day=1) + dt.timedelta(days=32)).replace(day=1).timestamp())


def day_of_ai(ai, now):
    """The day by which the AI service counts its requests, which ends at another hour than ours."""
    return dt.datetime.fromtimestamp(now, zoneinfo.ZoneInfo(ai.get("day_of") or "Asia/Bangkok")).strftime("%Y-%m-%d")


def expected(kind, letters):
    """Requests a job will take, a little high: portions of 1,000 letters that are never quite full, names before and a second try after."""
    return letters // 800 + 3 if kind == "translate" else letters // 12000 + 2
