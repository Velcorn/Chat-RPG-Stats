"""Season 1 boss thresholds from measured group strength and active players."""

from bisect import bisect_left
from collections import defaultdict
from itertools import accumulate
from statistics import median

from fightstats import iso_ts


def pools(powers):
    """Count and mean at each offered threshold, including all ties."""
    values = sorted(powers)
    if len(values) < 100:
        return []
    sums = list(accumulate(reversed(values)))
    rows = []
    for limit in range(0, values[-100] + 1, 10):
        n = len(values) - bisect_left(values, limit)
        rows.append([limit, n, sums[n - 1] / n])
    return rows


def best_step(steps, tried=0):
    """The lowest limit that looks safe, but none below `tried`, the lowest one used lately: the estimate has no fights
    to lean on there."""
    for step in steps:
        if step[2] >= 1.10 and step[0] >= tried:
            return [*step, "sure"]
    if steps:
        return [*steps[-1], "open" if steps[-1][2] >= 1 else "risky"]
    return None


def mark_guild_only(fights):
    """The fights with `go` set where only the guild could join: every one up to the boss's first win (the game's rule;
    its archive always says `guildOnly: false`)."""
    wins = [t for f, _ in fights if f.get("outcome") == "VICTORY" and (t := iso_ts(f.get("endedAt")))]
    first = min(wins, default=float("inf"))
    return [(f, {**d, "go": True} if (iso_ts(f.get("endedAt")) or first + 1) <= first else d) for f, d in fights]


def fight_row(f, d):
    gg, rec = d.get("gg"), d.get("rec")
    won = f.get("outcome") == "VICTORY" if f.get("outcome") else None
    return [iso_ts(f.get("endedAt")), f.get("channel"), d.get("min"), f.get("fighters"), d.get("power"),
            gg, gg / rec if gg is not None and rec else None, won, d.get("go")]


def factors_for(fights, rec, h, value_at):
    factors = []
    for f, d in fights:
        t = iso_ts(f.get("endedAt"))
        if t is None or not d.get("gg") or d.get("rec") != rec or (d.get("min") or 0) <= 0:
            continue
        if d.get("go") and not f.get("channel"):
            continue
        total = n = 0
        for login, series in h.power.items():
            if not value_at(h.active.get(login, []), t):
                continue
            if d.get("go") and value_at(h.guild.get(login, []), t) != f["channel"]:
                continue
            power = value_at(series, t)
            if power is not None and power >= d["min"]:
                total += power
                n += 1
        if n:
            factors.append(d["gg"] / (total / n))
            if len(factors) == 10:
                break
    return factors


def boss_limits(state, h, value_at):
    bosses = state.get("bosses") or {name: [rec, True] for name, rec in state.get("boss_rec", {}).items()}
    current = pools(p["gear"] for p in state.get("players", {}).values()
                    if p.get("active") and p.get("gear") is not None)
    grouped = defaultdict(list)
    for f in h.fights:
        if f.get("kind") == "BOSS":
            grouped[f.get("name")].append((f, h.fightx.get(f["id"], {})))

    rows = []
    for name, (rec, beaten) in bosses.items():
        fights = mark_guild_only(sorted(grouped[name], key=lambda pair: iso_ts(pair[0].get("endedAt")) or 0,
                                        reverse=True))
        tried = min([d["min"] for _, d in fights if d.get("min") is not None and d.get("rec") == rec][:10], default=0)
        factors = factors_for(fights, rec, h, value_at) if beaten and rec else []
        factor = median(factors) if len(factors) >= 3 else None
        steps = [[x, n, round(factor * mean / rec, 3)] for x, n, mean in current] if factor is not None else []
        rows.append({"name": name, "rec": rec, "beaten": beaten, "sample": len(factors), "factor": factor,
                     "best": best_step(steps, tried), "tried": tried, "steps": steps,
                     "fights": [fight_row(f, d) for f, d in fights[:10]]})
    return rows
