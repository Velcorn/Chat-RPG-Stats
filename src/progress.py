"""Calendar-day level and class snapshots, and aggregate class counts from fight reports."""

from collections import Counter, defaultdict
from datetime import datetime, time, timedelta
from math import ceil
from statistics import median

from fightstats import BERLIN, iso_ts


def middle(values, rounded):
    return rounded(median(values)) if values else None


def level_stats(values, rounded):
    ordered = sorted(values)
    n = len(ordered)
    return {"n": n, "median": middle(ordered, rounded),
            "p90": ordered[ceil(n * .9) - 1] if n else None, "max": ordered[-1] if n else None}


def class_fights(h, now):
    groups = {}
    since = None
    for f in h.fights:
        counts = h.fightx.get(f["id"], {}).get("cx")
        kind = f.get("kind")
        ended = iso_ts(f.get("endedAt"))
        if not counts or kind not in ("ADVENTURE", "RAID", "BOSS") or (ended and ended > now):
            continue
        if ended:
            since = min(since, ended) if since is not None else ended
        group = groups.setdefault(kind, {"fights": 0, "wins": 0, "rows": {}})
        won = f.get("outcome") == "VICTORY"
        group["fights"] += 1
        group["wins"] += won
        for key, (fighters, fallen) in counts.items():
            cls, spec = key.split("/", 1)
            row = group["rows"].setdefault(key, {"cls": cls, "spec": spec, "fighters": 0,
                                                  "fallen": 0, "fights": 0, "wins": 0})
            row["fighters"] += fighters
            row["fallen"] += fallen
            row["fights"] += 1
            row["wins"] += won
    for group in groups.values():
        group["rows"] = sorted(group["rows"].values(), key=lambda r: (-r["fighters"], r["cls"], r["spec"]))
    return groups, since


def progress(h, players, details, now, rounded):
    if h.first is None or h.first > now:
        return None
    active = {login: p for login, p in players.items() if p.get("active")}
    changes = {login: iter(h.details.get(login, ())) for login in active}
    pending = {login: next(series, None) for login, series in changes.items()}
    profiles = {login: {} for login in active}
    day = datetime.fromtimestamp(h.first, BERLIN).date()
    today = datetime.fromtimestamp(now, BERLIN).date()
    days, daily, classes = [], [], []
    previous = {}
    guild_gains = defaultdict(list)

    state_day = datetime.fromtimestamp(h.last, BERLIN).date()
    while day <= today:
        tomorrow = day + timedelta(days=1)
        cutoff = now if day == today else datetime.combine(tomorrow, time(), BERLIN).timestamp() - 1
        levels, cls_counts, spec_counts = {}, Counter(), Counter()
        none = 0
        for login, profile in profiles.items():
            while (change := pending[login]) is not None and change[0] <= cutoff:
                profile.update(change[1])
                pending[login] = next(changes[login], None)
            if day == state_day and h.last <= now:
                profile.update(details.get(login, {}))
            if profile.get("lvl") is not None:
                levels[login] = profile["lvl"]
            if cls := profile.get("cls"):
                cls_counts[cls] += 1
                spec_counts[f"{cls}/{profile.get('spec') or ''}"] += 1
            elif profile.get("lvl") is not None or "cls" in profile:
                none += 1
        gains = {login: lvl - previous[login] for login, lvl in levels.items() if login in previous}
        if (today - day).days < 7:
            for login, gain in gains.items():
                if guild := active[login].get("guild"):
                    guild_gains[guild].append(gain)
        days.append(day.isoformat())
        daily.append({**level_stats(levels.values(), rounded), "gain": middle(gains.values(), rounded)})
        classes.append({"n": sum(cls_counts.values()), "none": none, "cls": cls_counts, "spec": spec_counts})
        previous, day = levels, tomorrow

    guild_levels = defaultdict(list)
    for login, lvl in levels.items():
        if guild := active[login].get("guild"):
            guild_levels[guild].append(lvl)
    guilds = {guild: {"n": len(values), "median": middle(values, rounded),
                      "gain7": middle(guild_gains[guild], rounded)}
              for guild, values in guild_levels.items() if len(values) >= 5}
    fights, since = class_fights(h, now)
    if not (fights or any(d["n"] for d in daily) or any(c["n"] or c["none"] for c in classes)):
        return None
    latest = {k: v for k, v in daily[-1].items() if k != "gain"}
    return {"days": days, "levels": {"now": {**latest, "hist": Counter(map(str, levels.values()))},
                                    "daily": daily, "guilds": guilds},
            "classes": classes, "fights": fights, "fights_since": since}
