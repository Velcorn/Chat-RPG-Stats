"""Daily snapshots, benchmarks, peer growth, patch markers and freshness for the Season 1 build.

The Season 1 build writes `data/daily.json` (one snapshot per Berlin day), extends `summary.json` (patch markers
from the observed rule changes with their fight numbers, the freshness) and every player page (verified
Kampfkraft, benchmarks, peer growth); the beta build stays without all of it. The Kampfkraft counts as verified
only while the player is in a guild: it comes from the guild pages, everything else is the board gear score.
"""
from __future__ import annotations

import bisect
import json
import statistics
from collections import Counter, defaultdict
from datetime import datetime
from math import ceil
from pathlib import Path

import collect
from fightstats import BERLIN, iso_ts, pct

DAY = 86400
PEERS_MIN = 8  # a group shows benchmarks and peer medians from this many players on
PATCH_DAYS = 3  # full days of fights on each side of a patch marker, at least 2
STALE = 40 * 60  # outside the night pause the data counts as stale this many seconds after the last run
PAUSE_FROM, PAUSE_TO = 5, 8 * 60 + 55  # the night pause in minutes of the day: 00:05 to 08:55 Berlin


def value_at(series: list, t: float):
    """The value at time `t`, or None if the series starts later (the same rule as build.value_at)."""
    i = bisect.bisect_right([p[0] for p in series], t)
    return series[i - 1][1] if i else None


def daily_snapshots(days: Path) -> list[dict]:
    """One snapshot per Berlin calendar day with at least one run, ascending, for `data/daily.json`.

    Replays the day files like build.History, keeps the current values per player and closes a day when the
    first record of the next one arrives: `ts` is the last run of the day, a profiles part belongs to the same
    run, a backfill file is no run. A day without runs is missing; today counts while it is only partial.
    """
    players: dict[str, dict] = {}
    board: list = []  # the latest gear board, the official AW order
    on_board: set[str] = set()
    day = None
    out = []
    for f in sorted(days.glob("*.jsonl")):
        for line in f.read_text("utf-8").splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            if rec.get("part") == "backfill":
                continue
            t = rec["t"]
            date = f"{datetime.fromtimestamp(t, BERLIN):%Y-%m-%d}"
            # Only a core run closes and starts a day: a profiles part belongs to the day of the run it adds to,
            # even when it crosses midnight, and a day without a core run is never emitted.
            if rec.get("part") != "profiles":
                if day and date != day["date"]:
                    if day["runs"]:
                        out.append(day_snapshot(day, players, board))
                    day = None
                if day is None:
                    day = {"date": date, "ts": t, "runs": 0}
                day["runs"] += 1
                day["ts"] = t
            for login, p in rec.get("players", {}).items():
                players.setdefault(login, {}).update({k: p[k] for k in ("gs", "gear", "guild", "active") if k in p})
            for login, d in rec.get("details", {}).items():
                me = players.setdefault(login, {})
                me.update({k: d[k] for k in ("cls", "spec", "lvl", "silver") if k in d})
                # Until 10.12.2026 the collector kept no score for Season 1 profiles off the board (build.History).
                if "attrs" in d and login not in on_board and (gs := collect.attrs_score(d["attrs"])) is not None:
                    me["gs"] = gs
            if "gear" in rec.get("boards", {}):
                board = rec["boards"]["gear"]
                on_board = {login for login, _ in board}
                for login, score in board:
                    if score is not None:  # the board value is kept, so its order makes sense (collect.state_from)
                        players.setdefault(login, {})["gs"] = score
    if day and day["runs"]:
        out.append(day_snapshot(day, players, board))
    return out


def day_snapshot(day: dict, players: dict, board: list) -> dict:
    """One day of `daily.json` at the state of its last run: counts, the two top 100 and the shares."""
    actives = [login for login, p in players.items() if p.get("active")]
    classes = Counter(players[x].get("cls") or "UNBEKANNT" for x in actives)
    specs = Counter(f"{players[x].get('cls') or 'UNBEKANNT'}/{players[x].get('spec') or 'UNBEKANNT'}"
                    for x in actives)
    levels: dict[str, Counter] = defaultdict(Counter)
    spec_levels: dict[str, Counter] = defaultdict(Counter)
    for x in actives:
        p = players[x]
        if p.get("cls") and p.get("lvl") is not None:
            levels[p["cls"]][p["lvl"]] += 1
            if p.get("spec"):
                spec_levels[f"{p['cls']}/{p['spec']}"][p["lvl"]] += 1
    guilds = Counter(players[x]["guild"] for x in actives if players[x].get("guild"))
    verified = [x for x, p in players.items() if p.get("guild") and p.get("gear") is not None]
    verified.sort(key=lambda x: (-players[x]["gear"], -(players[x].get("silver") or 0), x))  # ties: silver, login

    def row(login, value):
        p = players.get(login, {})
        return [login, value, p.get("cls"), p.get("spec"), p.get("guild"), p.get("lvl")]

    aw_top = [row(login, score if score is not None else players.get(login, {}).get("gs"))
              for login, score in board[:100]]
    kk_top = [row(x, players[x]["gear"]) for x in verified[:100]]
    known = len(players)
    cls_known = sum(1 for p in players.values() if p.get("cls") is not None)
    spec_known = sum(1 for p in players.values() if p.get("spec") is not None)
    return {"date": day["date"], "ts": day["ts"], "runs": day["runs"],
            "players": {"known": known,
                        "active": len(actives),
                        "aw_known": sum(1 for p in players.values() if p.get("gs") is not None),
                        "kk_verified": len(verified),
                        "cls_known": cls_known, "spec_known": spec_known,
                        "cls_unknown": known - cls_known, "spec_unknown": known - spec_known},
            "aw_top": aw_top, "kk_top": kk_top,
            "aw_cutoff": aw_top[99][1] if len(aw_top) >= 100 else None,
            "kk_cutoff": kk_top[99][1] if len(kk_top) >= 100 else None,
            "classes_active": dict(sorted(classes.items())),
            "spec_by_level": {key: dict(sorted(count.items())) for key, count in sorted(spec_levels.items())},
            "specs_active": dict(sorted(specs.items())),
            "cls_by_level": {cls: {str(lvl): n for lvl, n in sorted(count.items())}
                             for cls, count in sorted(levels.items())},
            "guild_counts": dict(sorted(guilds.items(), key=lambda kv: (-kv[1], kv[0])))}


def percentile(values: list, q: float):
    """The nearest-rank percentile of `values`: the value that a share of q reaches at most."""
    return sorted(values)[ceil(q * len(values)) - 1]


def benchmark_groups(players: dict, details: dict) -> dict:
    """The active players with a known gear score per class, class with spec and guild, plus their scores per
    level, all sorted once for every player page."""
    out: dict = {"class": defaultdict(list), "spec": defaultdict(list), "guild": defaultdict(list),
                 "class_levels": defaultdict(list), "spec_levels": defaultdict(list),
                 "guild_levels": defaultdict(list)}
    for x in (x for x in players if players[x].get("active") and players[x].get("gs") is not None):
        d = details.get(x, {})
        cls, spec, guild = d.get("cls"), d.get("spec"), players[x].get("guild")
        lvl, gs = d.get("lvl"), players[x]["gs"]
        out["class"][cls].append(gs)
        out["spec"][(cls, spec)].append(gs)
        if guild:
            out["guild"][guild].append(gs)
        if lvl is not None:
            out["class_levels"][(cls, lvl)].append(gs)
            out["spec_levels"][(cls, spec, lvl)].append(gs)
            if guild:
                out["guild_levels"][(guild, lvl)].append(gs)
    for table in out:
        out[table] = {key: sorted(values) for key, values in out[table].items()}
    return out


def benchmarks(login: str, groups: dict, players: dict, details: dict) -> dict:
    """The gear score of a player against class, specialization and guild (the active players with a known
    score, the player counts along): number, median and 90 % value as nearest-rank percentiles, the share of the
    group at or below the own score, and the median again for the members within two levels. Groups under
    PEERS_MIN players stay out, a level-matched group under PEERS_MIN players gives null."""
    me, d, out = players[login]["gs"], details.get(login, {}), {}
    guild = players[login].get("guild")  # the guild lives with the players, the profiles do not carry it
    for key, table, mine, levels, lvl_key in (
            ("class", groups["class"], d.get("cls"), groups["class_levels"], lambda lvl: (d.get("cls"), lvl)),
            ("spec", groups["spec"], (d.get("cls"), d.get("spec")), groups["spec_levels"],
             lambda lvl: (d.get("cls"), d.get("spec"), lvl)),
            ("guild", groups["guild"], guild, groups["guild_levels"], lambda lvl: (guild, lvl))):
        if mine is None and key == "guild":
            continue
        values = table.get(mine, [])
        if len(values) < PEERS_MIN:
            continue
        row = {"n": len(values), "aw_p50": percentile(values, .5), "aw_p90": percentile(values, .9),
               "aw_pct": round(100 * bisect.bisect_right(values, me) / len(values), 1)}
        if d.get("lvl") is not None:
            near = []
            for lvl in range(d["lvl"] - 2, d["lvl"] + 3):
                near += levels.get(lvl_key(lvl), [])
            row["lvl_matched"] = ({"n": len(near), "aw_p50": percentile(sorted(near), .5)}
                                  if len(near) >= PEERS_MIN else None)
        out[key] = row
    return out


def gained(series: list, start: float, fallback: bool = False):
    """The gain since `start`; with `fallback` (the season span) from the first known value if the series starts
    later, without it None (the 7 and 14 days need data old enough)."""
    if not series:
        return None
    then = value_at(series, start)
    if then is None and fallback and series[0][0] >= start:
        then = series[0][1]
    return None if then is None or series[-1][1] is None else series[-1][1] - then


def peer_gains(h, players: dict, now: float, season_start: float | None) -> dict:
    """The gear gain of every active player with a known score, for 7 and 14 days and since the season start:
    {span: {login: gain}}, only gains with data old enough. Once for all player pages."""
    spans = {"7d": (now - 7 * DAY, False), "14d": (now - 14 * DAY, False)}
    if season_start is not None:
        spans["season"] = (season_start, True)
    return {span: {x: g for x, series in h.gs.items()
                   if players.get(x, {}).get("active") and players[x].get("gs") is not None
                   and (g := gained(series, start, fallback)) is not None}
            for span, (start, fallback) in spans.items()}


def growth_medians(players: dict, details: dict, gains: dict) -> dict:
    """The median gain per span and peer group (class, class with spec, guild; the active players with a known
    score, the player himself included, from PEERS_MIN values on): {(span, kind, group key): median}."""
    base = [x for x in players if players[x].get("active") and players[x].get("gs") is not None]
    out = {}
    for span, rows in gains.items():
        for kind, key_of in (("class", lambda x: details.get(x, {}).get("cls")),
                             ("spec", lambda x: (details.get(x, {}).get("cls"),
                                                 details.get(x, {}).get("spec"))),
                             ("guild", lambda x: players[x].get("guild"))):
            table = defaultdict(list)
            for x in base:
                key = key_of(x)
                if key is not None or kind != "guild":  # class and spec keep their unknown groups
                    if (g := rows.get(x)) is not None:
                        table[key].append(g)
            for key, values in table.items():
                if len(values) >= PEERS_MIN:
                    out[(span, kind, key)] = statistics.median(values)
    return out


def peer_growth(login: str, players: dict, details: dict, gains: dict, medians: dict) -> dict:
    """The gear gain of a player (me) against the medians of class, specialization and guild, for 7 and 14 days
    and the season; null without data old enough or in groups under PEERS_MIN values. The guild comes from the
    players (it is not part of the profiles)."""
    d = details.get(login, {})
    keys = {"class": d.get("cls"), "spec": (d.get("cls"), d.get("spec")),
            "guild": players.get(login, {}).get("guild")}
    return {span: {"me": rows.get(login),
                   **{f"{kind}_median": medians.get((span, kind, key)) for kind, key in keys.items()}}
            for span, rows in gains.items()}


def patches(rules_log: list, now: float) -> list[dict]:
    """One patch marker per observed game rule change (History.rules_log), ascending, none in the future. Rule
    changes the collector never saw do not appear."""
    return sorted(({"ts": t, "date": f"{datetime.fromtimestamp(t, BERLIN):%Y-%m-%d}",
                    "title": f"Regel geändert: {rule}: {old} -> {new}"}
                   for t, rule, old, new in rules_log if t <= now), key=lambda marker: marker["ts"])


def patch_stats(fights: list, fightx: dict, now: float, marker_list: list, first: float | None) -> list[dict]:
    """Descriptive fight numbers around the newest patch markers with at least two full days of fight data on
    both sides: days (full Berlin days per side, 3 where the data reaches that far, else 2), fights, win percent
    and the median of the mean silver the survivors got per fight. Descriptive only, no cause."""
    out = []
    for marker in reversed(marker_list):
        p = marker["ts"]
        for days in range(PATCH_DAYS, 1, -1):
            if first is not None and p - days * DAY >= first and p + days * DAY <= now:
                break
        else:
            continue
        sides = {}
        for name, lo, hi in (("before", p - days * DAY, p), ("after", p, p + days * DAY)):
            window = [f for f in fights if (t := iso_ts(f.get("endedAt"))) and lo <= t < hi]
            pay = [d["pay"][0] for f in window if (d := fightx.get(f["id"], {})).get("pay")
                   and d["pay"][0] is not None]
            sides[name] = {"days": days, "fights": len(window),
                           "win_pct": pct(sum(f.get("outcome") == "VICTORY" for f in window), len(window)),
                           "payout_median": statistics.median(pay) if pay else None}
        out.append({"ts": p, "title": marker["title"], **sides})
        if len(out) == 3:
            break
    return out[::-1]


def freshness(now: float, last_run: float | None) -> dict:
    """Whether the collector is in its night pause (00:05 to 08:55 Berlin, nothing is stale in it) and whether
    the data counts as stale otherwise: more than STALE after the last run."""
    local = datetime.fromtimestamp(now, BERLIN)
    paused = PAUSE_FROM <= local.hour * 60 + local.minute < PAUSE_TO
    return {"last_run": int(last_run) if last_run is not None else None,
            "stale": not paused and last_run is not None and now - last_run > STALE,
            "paused": paused}
