"""Calendar-day player aggregates, fight class counts and guild buildings."""

from bisect import bisect_right
from collections import Counter, defaultdict
from datetime import datetime, time, timedelta
from itertools import pairwise
from math import ceil
from statistics import mean, median

from fightstats import BERLIN, iso_ts

SLOTS = ("WEAPON", "SHIELD", "HELMET", "CHESTPLATE", "GLOVES", "LEGGINGS", "BOOTS", "RING", "RING_2")
RARE = {"SELTEN", "EPISCH", "LEGENDAER"}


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
        for key, counts_row in counts.items():
            fighters, fallen = counts_row[:2]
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


def item_progress(h, watch, cutoffs, rounded):
    def at(series, cutoff):
        i = bisect_right(series, cutoff, key=lambda point: point[0])
        return series[i - 1][1] if i else {}

    daily = []
    for cutoff in cutoffs:
        profiles = ({login: entry.get("items", {}) for login, entry in watch.items()} if h.last <= cutoff
                    else {login: at(h.items.get(login, ()), cutoff) for login in watch})
        worn = [list(items.values()) for items in profiles.values() if items]
        rarity = Counter(it[2] for pieces in worn for it in pieces if it[2])
        total = sum(map(len, worn))
        averages = [mean(levels) for pieces in worn if (levels := [it[1] for it in pieces if it[1] is not None])]
        stats = level_stats(averages, rounded)
        daily.append({"n": len(worn), "median": stats["median"],
                      "p90": rounded(stats["p90"]) if stats["p90"] is not None else None,
                      "pieces": middle(list(map(len, worn)), rounded),
                      "rare": rounded(sum(rarity[k] for k in RARE) / total) if total else None})
    n = daily[-1]["n"]
    if not any(row["n"] for row in daily):
        return None
    slots = []
    for slot in SLOTS:
        pieces = [items[slot] for items in profiles.values() if slot in items]
        if pieces:
            stats = level_stats([it[1] for it in pieces if it[1] is not None], rounded)
            slots.append({"slot": slot, **stats, "n": len(pieces), "worn": rounded(len(pieces) / n),
                          **{key: Counter(it[i] for it in pieces if it[i])
                             for key, i in (("rarity", 2), ("main", 9), ("type", 10))}})
    return {"n": n, "slots": slots, "rarity": rarity, "daily": daily}


def building_progress(h, guilds, now):
    rows = []
    keys = {}
    for login, g in guilds.items():
        if not g.get("members"):
            continue
        levels = g.get("buildings") or {}
        keys.update(dict.fromkeys(levels))
        changes = []
        for (_, before), (t, after) in pairwise(h.buildings.get(login, ())):
            if t > now:
                break
            for key in dict.fromkeys((*after, *before)):
                old, new = before.get(key) or 0, after.get(key) or 0
                if old != new:
                    changes.append([t, key, old, new])
        rows.append(({"guild": login, "name": g.get("name") or login, "levels": levels,
                      "sum": sum(v or 0 for v in levels.values()), "tax": g.get("tax"),
                      "changes": changes[::-1][:10]}, g.get("treasury") or 0))
    if keys:
        rows.sort(key=lambda row: (row[0]["sum"], row[1]), reverse=True)
        return {"keys": list(keys), "guilds": [row for row, _ in rows]}
    return None


def progress(h, players, details, now, rounded, state=None):
    if h.first is None or h.first > now:
        return None
    active = {login: p for login, p in players.items() if p.get("active")}
    changes = {login: iter(h.details.get(login, ())) for login in active}
    pending = {login: next(series, None) for login, series in changes.items()}
    profiles = {login: {} for login in active}
    day = datetime.fromtimestamp(h.first, BERLIN).date()
    today = datetime.fromtimestamp(now, BERLIN).date()
    days, daily, classes, scores = [], [], [], []
    score_history = {x: iter(series) for x, series in h.gs.items()}
    upcoming = {x: next(series, None) for x, series in score_history.items()}
    observed = {}
    cutoffs = []
    previous = {}
    guild_gains = defaultdict(list)

    state_day = datetime.fromtimestamp(h.last, BERLIN).date()
    while day <= today:
        tomorrow = day + timedelta(days=1)
        cutoff = now if day == today else datetime.combine(tomorrow, time(), BERLIN).timestamp() - 1
        cutoffs.append(cutoff)
        for x, series in score_history.items():
            while (point := upcoming[x]) is not None and point[0] <= cutoff:
                observed[x] = point[1]
                upcoming[x] = next(series, None)
        current = [p.get("gs") for p in players.values()] if day == today else list(observed.values())
        ordered = sorted((v for v in current if v is not None), reverse=True)
        scores.append({"n": len(ordered), "median": middle(ordered, rounded),
                       "top": [ordered[ceil(len(ordered) * k / 100) - 1] if ordered else None for k in (1, 5, 10, 25)]})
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
    state = state or {}
    extra = {}
    if items := item_progress(h, state.get("watch", {}), cutoffs, rounded):
        extra["items"] = items
    if buildings := building_progress(h, state.get("guilds", {}), now):
        extra["buildings"] = buildings
    if not (extra or fights or any(d["n"] for d in daily) or any(c["n"] or c["none"] for c in classes)):
        return None
    latest = {k: v for k, v in daily[-1].items() if k != "gain"}
    return {"days": days, "scores": scores, "levels": {"now": {**latest, "hist": Counter(map(str, levels.values()))},
                                    "daily": daily, "guilds": guilds},
            "classes": classes, "fights": fights, "fights_since": since, **extra}
