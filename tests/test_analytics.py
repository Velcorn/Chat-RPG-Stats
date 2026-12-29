"""Daily snapshots, benchmarks, patch markers and freshness on made-up data (Season 1 build)."""
import json
import tempfile
import unittest
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path

import analytics
import build
from fightstats import BERLIN

DAY = 86400


def ts(year, month, day, hour=0, minute=0, second=0):
    return int(datetime(year, month, day, hour, minute, second, tzinfo=BERLIN).timestamp())


def iso(t):
    return datetime.fromtimestamp(t, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def rec(t, players=None, details=None, board=None, part=None):
    out = {"t": t, "req": 15}
    if players:
        out["players"] = players
    if details:
        out["details"] = details
    if board is not None:
        out["boards"] = {"gear": board}
    if part:
        out["part"] = part
    return out


class Season:
    """A collection folder with day files and a state, built like the Action would."""

    def __init__(self, beta=False):
        self.data = Path(tempfile.mkdtemp())
        self.dir = self.data / "days" if beta else self.data / "collections" / "season1" / "days"
        self.dir.mkdir(parents=True)
        self.state = {}

    def write(self, records):
        by_day = defaultdict(list)
        for r in records:
            day = datetime.fromtimestamp(r["t"], BERLIN).strftime("%Y-%m-%d")
            by_day[day].append(r)
        for day, rows in by_day.items():
            with (self.dir / f"{day}.jsonl").open("a") as fh:
                fh.writelines(json.dumps(r) + "\n" for r in rows)

    def build(self, now, beta=False):
        folder = self.data if beta else self.data / "collections" / "season1"
        (folder / "state.json").write_text(json.dumps(self.state))
        out = Path(tempfile.mkdtemp())
        return build.build(self.data, out, now, season="beta" if beta else "season1"), out / "data"


def snapshot(records):
    season = Season()
    season.write(records)
    return analytics.daily_snapshots(season.dir)


def season_state():
    """Two guilds, one without an official total, and a guildless board player."""
    return {
        "players": {"a": {"name": "a", "gs": 300, "gear": 320, "guild": "karni", "active": True, "donated": 100},
                    "b": {"name": "b", "gs": 280, "gear": 290, "guild": "karni", "active": True, "donated": 50},
                    "c": {"name": "c", "gs": 200, "gear": None, "guild": "karni", "active": True, "donated": 10},
                    "d": {"name": "d", "gs": 240, "gear": 240, "guild": "leer", "active": True, "donated": 5},
                    "e": {"name": "e", "gs": 150, "gear": None, "guild": "zweit", "active": True, "donated": 1},
                    "solo": {"name": "solo", "gs": 250, "gear": 260, "guild": None, "active": True}},
        "details": {"a": {"cls": "JAEGER", "spec": "TIERHERRSCHAFT", "lvl": 10, "silver": 100},
                    "b": {"cls": "JAEGER", "spec": "TIERHERRSCHAFT", "lvl": 8, "silver": 90},
                    "c": {"cls": "KRIEGER", "lvl": 9, "silver": 80},
                    "d": {"cls": "PRIESTER", "lvl": 6, "silver": 70},
                    "solo": {"cls": "MAGIER", "spec": "FEUER", "lvl": 7, "silver": 60}},
        "guilds": {"karni": {"name": "Karni", "treasury": 1000, "members": 3, "active": 3, "gear": 910},
                   "leer": {"name": "Leer", "treasury": 900, "members": 1, "active": 1, "gear": None},
                   "zweit": {"name": "Zweit", "treasury": 2000, "members": 1, "active": 1, "gear": None}},
        "boards": {"gear": [["a", 300], ["b", 280], ["solo", 250], ["d", 240], ["c", 200], ["e", 150]]}}


class DailyTests(unittest.TestCase):
    def test_a_day_without_runs_produces_no_entry_and_today_counts(self):
        snaps = snapshot([rec(ts(2026, 12, 14, 9)), rec(ts(2026, 12, 16, 9)), rec(ts(2026, 12, 16, 20))])
        self.assertEqual([(s["date"], s["ts"], s["runs"]) for s in snaps],
                         [("2026-12-14", ts(2026, 12, 14, 9), 1),
                          ("2026-12-16", ts(2026, 12, 16, 20), 2)])  # 15 has no run, today counts partially

    def test_runs_at_2359_and_0001_land_on_the_right_day(self):
        snaps = snapshot([rec(ts(2026, 12, 14, 23, 59)), rec(ts(2026, 12, 15, 0, 1))])
        self.assertEqual([(s["date"], s["ts"]) for s in snaps],
                         [("2026-12-14", ts(2026, 12, 14, 23, 59)), ("2026-12-15", ts(2026, 12, 15, 0, 1))])

    def test_a_profiles_part_adds_to_the_same_run(self):
        t = ts(2026, 12, 14, 9)
        snaps = snapshot([rec(t), rec(t + 60, part="profiles", details={"a": {"cls": "JAEGER"}})])
        self.assertEqual((snaps[0]["runs"], snaps[0]["ts"]), (1, t))
        self.assertEqual(snaps[0]["players"], {"known": 1, "active": 0, "aw_known": 0, "kk_verified": 0,
                                               "cls_known": 1, "spec_known": 0,
                                               "cls_unknown": 0, "spec_unknown": 1})

    def test_kk_tie_orders_by_silver_then_login(self):
        players = {"a": {"gs": 100, "gear": 200, "guild": "g", "active": True},
                   "b": {"gs": 100, "gear": 200, "guild": "g", "active": True},
                   "c": {"gs": 90, "gear": 210, "guild": "g", "active": True}}
        details = {"a": {"silver": 50}, "b": {"silver": 70}}
        board = [["c", 90], ["a", 100], ["b", 100]]
        snaps = snapshot([rec(ts(2026, 12, 14, 9), players=players, details=details, board=board)])
        self.assertEqual([[r[0], r[1]] for r in snaps[0]["kk_top"]], [["c", 210], ["b", 200], ["a", 200]])
        self.assertEqual(snaps[0]["kk_cutoff"], None)

    def test_board_only_player_and_guild_leaver_stay_out_of_kk_top(self):
        records = [
            rec(ts(2026, 12, 14, 9),
                players={"a": {"gs": 100, "gear": 150, "guild": "g", "active": True},
                         "solo": {"gs": 400, "gear": 400, "guild": None},
                         "gone": {"gs": 80, "gear": 90, "guild": "g", "active": True}},
                board=[["solo", 400], ["a", 100], ["gone", 80]]),
            rec(ts(2026, 12, 15, 9), players={"gone": {"guild": None, "active": None}}),
        ]
        snaps = snapshot(records)
        self.assertEqual([r[0] for r in snaps[0]["kk_top"]], ["a", "gone"])
        self.assertEqual([r[0] for r in snaps[1]["kk_top"]], ["a"])  # solo has no guild, gone left theirs
        self.assertIn("solo", [r[0] for r in snaps[1]["aw_top"]])  # the AW board keeps them both days

    def test_class_sums_come_out_exactly_active(self):
        players = {"a": {"gs": 300, "gear": 300, "guild": "g", "active": True},
                   "b": {"gs": 200, "gear": 200, "guild": "g", "active": True},
                   "u": {"gs": 100, "active": True},
                   "off": {"gs": 50, "active": False}}
        details = {"a": {"cls": "JAEGER", "spec": "TIERHERRSCHAFT", "lvl": 5},
                   "b": {"cls": "KRIEGER", "lvl": 6}}
        board = [["a", 300], ["b", 200], ["u", 100]]
        snaps = snapshot([rec(ts(2026, 12, 14, 9), players=players, details=details, board=board)])
        day = snaps[0]
        self.assertEqual(day["players"]["active"], 3)
        self.assertEqual(day["classes_active"], {"JAEGER": 1, "KRIEGER": 1, "UNBEKANNT": 1})
        self.assertEqual(day["specs_active"], {"JAEGER/TIERHERRSCHAFT": 1, "KRIEGER/UNBEKANNT": 1,
                                               "UNBEKANNT/UNBEKANNT": 1})
        self.assertEqual(sum(day["classes_active"].values()), day["players"]["active"])
        self.assertEqual(sum(day["specs_active"].values()), day["players"]["active"])
        self.assertEqual(day["cls_by_level"], {"JAEGER": {"5": 1}, "KRIEGER": {"6": 1}})
        self.assertEqual(day["guild_counts"], {"g": 2})

    def test_cutoffs_are_the_value_of_rank_100(self):
        board = [[f"p{i:03d}", 500 - i] for i in range(100)]
        players = {login: {"gs": score, "gear": score + 20, "guild": "g", "active": True}
                   for login, score in board}
        snaps = snapshot([rec(ts(2026, 12, 14, 9), players=players, board=board)])
        self.assertEqual((snaps[0]["aw_cutoff"], snaps[0]["kk_cutoff"]), (401, 421))
        self.assertEqual(len(snaps[0]["aw_top"]), len(snaps[0]["kk_top"]), 100)


class BenchmarksTests(unittest.TestCase):
    def players_10(self):
        players = {f"p{i}": {"active": True, "gs": 100 + i} for i in range(10)}
        details = {f"p{i}": {"cls": "JAEGER", "spec": "X", "lvl": 10} for i in range(10)}
        return players, details

    def test_percentile_nearest_rank(self):
        self.assertEqual(analytics.percentile([3, 1, 2], .5), 2)
        self.assertEqual(analytics.percentile([10 * i for i in range(1, 11)], .9), 90)

    def test_benchmarks_math(self):
        players, details = self.players_10()
        b = analytics.benchmarks("p0", analytics.benchmark_groups(players, details), players, details)
        self.assertEqual(b["class"], {"n": 10, "aw_p50": 104, "aw_p90": 108, "aw_pct": 10.0,
                                      "lvl_matched": {"n": 10, "aw_p50": 104}})
        self.assertEqual(b["spec"], b["class"])
        self.assertNotIn("guild", b)

    def test_groups_under_8_stay_out(self):
        players, details = self.players_10()
        for i in (5, 6, 7):
            del players[f"p{i}"], details[f"p{i}"]
        b = analytics.benchmarks("p0", analytics.benchmark_groups(players, details), players, details)
        self.assertEqual(b, {})

    def test_a_small_level_matched_group_gives_null(self):
        players, details = self.players_10()
        details["p0"]["lvl"] = 13
        b = analytics.benchmarks("p0", analytics.benchmark_groups(players, details), players, details)
        self.assertIsNone(b["class"]["lvl_matched"])


class PeerGrowthTests(unittest.TestCase):
    def history(self, gains, t0, days=8):
        records = []
        for d in range(days):
            t = t0 + d * DAY
            players = {x: {"gs": 100 + g * d, "guild": "g", "active": True} for x, g in gains.items()}
            records.append(rec(t, players=players, board=[[x, 100 + g * d] for x, g in gains.items()]))
        return build.History(records)

    def growth(self, gains, t0, days=8):
        h = self.history(gains, t0, days)
        players = {x: {"active": True, "gs": 100 + g * (days - 1), "guild": "g"} for x, g in gains.items()}
        details = {x: {"cls": "JAEGER", "spec": "X"} for x in gains}
        gains_by_span = analytics.peer_gains(h, players, t0 + 7 * DAY, t0)
        medians = analytics.growth_medians(players, details, gains_by_span)
        return analytics.peer_growth("me", players, details, gains_by_span, medians)

    def test_me_against_the_peer_medians(self):
        g = self.growth({"me": 3, **{f"p{i}": 1 for i in range(9)}}, ts(2026, 12, 20))
        self.assertEqual(g["7d"], {"me": 21, "class_median": 7.0, "spec_median": 7.0, "guild_median": 7.0})
        self.assertEqual(g["season"]["me"], 21)
        self.assertIsNone(g["14d"]["me"])  # eight days of history are not 14 days old

    def test_under_8_peers_gives_null(self):
        g = self.growth({"me": 3, **{f"p{i}": 1 for i in range(6)}}, ts(2026, 12, 20))
        self.assertEqual(g["7d"]["me"], 21)
        self.assertIsNone(g["7d"]["class_median"])

    def test_without_data_old_enough_everything_is_null(self):
        t0 = ts(2026, 12, 20)
        h = build.History([rec(t0 + 6 * DAY, players={"me": {"gs": 100}})])
        players = {"me": {"active": True, "gs": 100}}
        details = {"me": {"cls": "JAEGER"}}
        gains_by_span = analytics.peer_gains(h, players, t0 + 7 * DAY, t0)
        self.assertEqual(gains_by_span, {"7d": {}, "14d": {}, "season": {"me": 0}})
        medians = analytics.growth_medians(players, details, gains_by_span)
        g = analytics.peer_growth("me", players, details, gains_by_span, medians)
        self.assertIsNone(g["7d"]["me"])
        self.assertIsNone(g["7d"]["class_median"])
        self.assertEqual(g["season"]["me"], 0)  # the season falls back to the first known value


class PatchesTests(unittest.TestCase):
    def test_rules_log_becomes_ascending_markers(self):
        log = [[ts(2026, 12, 20, 10), "questCooldownMinutes", 60, 45],
               [ts(2026, 12, 18, 10), "bossGearBonus", 5, 10]]
        markers = analytics.patches(log, ts(2026, 12, 30))
        self.assertEqual([m["ts"] for m in markers], [ts(2026, 12, 18, 10), ts(2026, 12, 20, 10)])
        self.assertEqual([m["date"] for m in markers], ["2026-12-18", "2026-12-20"])
        self.assertEqual(markers[1]["title"], "Regel geändert: questCooldownMinutes: 60 -> 45")
        self.assertEqual(analytics.patches(log, ts(2026, 12, 18, 9)), [])  # none in the future


class PatchStatsTests(unittest.TestCase):
    def fight(self, fid, t, outcome="VICTORY"):
        return {"id": fid, "kind": "BOSS", "name": "Drache", "bossLevel": 2, "outcome": outcome,
                "endedAt": iso(t)}

    def test_before_and_after_windows(self):
        p = ts(2026, 12, 20, 12)
        fights = [self.fight(1, p - DAY), self.fight(2, p - 2 * DAY, "DEFEAT"),
                  self.fight(3, p + 3600), self.fight(4, p - 5 * DAY, "DEFEAT")]
        fightx = {1: {"pay": [100, 10]}, 2: {"pay": [200, None]}, 3: {"pay": [300, None]}, 4: {"pay": [9, None]}}
        stats = analytics.patch_stats(fights, fightx, p + 2 * DAY + 3600,
                                      [{"ts": p, "date": "2026-12-20", "title": "x"}], p - 3 * DAY)
        self.assertEqual(len(stats), 1)
        self.assertEqual(stats[0]["before"], {"days": 2, "fights": 2, "win_pct": 50.0, "payout_median": 150.0})
        self.assertEqual(stats[0]["after"], {"days": 2, "fights": 1, "win_pct": 100.0, "payout_median": 300})

    def test_a_patch_without_two_full_days_is_skipped(self):
        p = ts(2026, 12, 20, 12)
        self.assertEqual(analytics.patch_stats([], {}, p + DAY, [{"ts": p, "title": "x"}], p - DAY), [])


class FreshnessTests(unittest.TestCase):
    def test_pause_and_stale(self):
        self.assertEqual(analytics.freshness(ts(2026, 12, 29, 3), ts(2026, 12, 28, 20)),
                         {"last_run": ts(2026, 12, 28, 20), "stale": False, "paused": True})
        self.assertFalse(analytics.freshness(ts(2026, 12, 29, 5), ts(2026, 12, 29, 0))["stale"])
        self.assertTrue(analytics.freshness(ts(2026, 12, 29, 8, 54), ts(2026, 12, 29, 0))["paused"])
        self.assertFalse(analytics.freshness(ts(2026, 12, 29, 8, 55), ts(2026, 12, 29, 0))["paused"])
        self.assertFalse(analytics.freshness(ts(2026, 12, 29, 12, 40), ts(2026, 12, 29, 12))["stale"])
        self.assertTrue(analytics.freshness(ts(2026, 12, 29, 12), ts(2026, 12, 29, 11))["stale"])


class SeasonBuildTests(unittest.TestCase):
    def setUp(self):
        self.t = ts(2026, 12, 14, 9)
        self.season = Season()
        state = season_state()
        self.season.write([rec(self.t, players=state["players"], details=state["details"],
                               board=state["boards"]["gear"])])
        self.season.state = state
        self.summary, self.out = self.season.build(self.t + 900)

    def test_guilds_get_one_order_with_rank_sum_and_source(self):
        rows = [(g["login"], g["kk_rank"], g["kk_sum"], g["kk_source"]) for g in self.summary["guilds"]]
        self.assertEqual(rows, [("karni", 1, 610, "page"), ("zweit", 2, None, "sum"), ("leer", 3, 240, "sum")])

    def test_power_board_counts_verified_kampfkraft_only(self):
        self.assertEqual([(r["login"], r["power"]) for r in self.summary["power_board"]],
                         [("a", 320), ("b", 290), ("d", 240)])

    def test_player_pages_carry_the_new_fields(self):
        a = json.loads((self.out / "p" / "a.json").read_text())
        self.assertTrue(a["kk_verified"])
        self.assertIn("benchmarks", a)
        self.assertEqual(set(a["peer_growth"]), {"7d", "14d", "season"})
        solo = json.loads((self.out / "p" / "solo.json").read_text())
        self.assertFalse(solo["kk_verified"])
        e = json.loads((self.out / "p" / "e.json").read_text())
        self.assertIsNone(e["peer_growth"]["7d"]["guild_median"])

    def test_the_daily_file_and_the_summary_additions(self):
        daily = json.loads((self.out / "daily.json").read_text())
        self.assertEqual(daily["version"], 1)
        self.assertEqual([(d["date"], d["ts"], d["runs"]) for d in daily["days"]],
                         [("2026-12-14", self.t, 1)])
        day = daily["days"][0]
        self.assertEqual(day["players"]["kk_verified"], 3)
        self.assertEqual(sum(day["classes_active"].values()), day["players"]["active"])
        self.assertEqual(sum(day["specs_active"].values()), day["players"]["active"])
        self.assertEqual(self.summary["patches"], [])
        self.assertEqual(self.summary["patch_stats"], [])
        self.assertEqual(self.summary["freshness"], {"last_run": self.t, "stale": False, "paused": False})


class BetaBuildTests(unittest.TestCase):
    def test_the_beta_build_stays_without_the_new_data(self):
        t = ts(2026, 12, 14, 9)
        state = season_state()
        season = Season(beta=True)
        season.write([rec(t, players=state["players"], details=state["details"], board=state["boards"]["gear"])])
        season.state = state
        summary, out = season.build(t + 900, beta=True)
        self.assertNotIn("patches", summary)
        self.assertNotIn("patch_stats", summary)
        self.assertNotIn("freshness", summary)
        self.assertNotIn("kk_rank", summary["guilds"][0])
        self.assertNotIn("kk_sum", summary["guilds"][0])
        self.assertFalse((out / "daily.json").exists())
        page = json.loads((out / "p" / "a.json").read_text())
        self.assertNotIn("kk_verified", page)
        self.assertNotIn("benchmarks", page)
        self.assertNotIn("peer_growth", page)
        self.assertIn("solo", [r["login"] for r in summary["power_board"]])  # beta keeps everyone known


class GuildBenchmarkTests(unittest.TestCase):
    def test_the_guild_group_comes_from_the_players(self):
        players = {f"p{i}": {"active": True, "gs": 100 + i, "guild": "g"} for i in range(10)}
        details = {f"p{i}": {"cls": "JAEGER", "spec": "X", "lvl": 10} for i in range(10)}
        b = analytics.benchmarks("p0", analytics.benchmark_groups(players, details), players, details)
        self.assertEqual(b["guild"], {"n": 10, "aw_p50": 104, "aw_p90": 108, "aw_pct": 10.0,
                                      "lvl_matched": {"n": 10, "aw_p50": 104}})
        del players["p0"]["guild"]  # the measured player is not in the guild: no guild group for them
        b = analytics.benchmarks("p0", analytics.benchmark_groups(players, details), players, details)
        self.assertNotIn("guild", b)  # no guild, no guild group


class DailyEdgeTests(unittest.TestCase):
    def test_a_profiles_part_across_midnight_stays_with_the_previous_day(self):
        records = [rec(ts(2026, 12, 14, 23, 59), players={"a": {"gs": 100, "active": True}}),
                   rec(ts(2026, 12, 15, 0, 1), part="profiles", details={"b": {"cls": "JAEGER"}}),
                   rec(ts(2026, 12, 15, 0, 5), players={"a": {"gs": 110}})]
        snaps = snapshot(records)
        self.assertEqual([(s["date"], s["ts"], s["runs"]) for s in snaps],
                         [("2026-12-14", ts(2026, 12, 14, 23, 59), 1),
                          ("2026-12-15", ts(2026, 12, 15, 0, 5), 1)])  # no zero-run day, one entry per day
        self.assertEqual(snaps[0]["players"]["cls_known"], 1)  # the profiles part counts for the earlier day

    def test_kk_tie_on_silver_too_orders_by_login(self):
        players = {"z": {"gs": 100, "gear": 200, "guild": "g", "active": True},
                   "a": {"gs": 100, "gear": 200, "guild": "g", "active": True}}
        details = {"z": {"silver": 50}, "a": {"silver": 50}}
        snaps = snapshot([rec(ts(2026, 12, 14, 9), players=players, details=details,
                              board=[["a", 100], ["z", 100]])])
        self.assertEqual([r[0] for r in snaps[0]["kk_top"]], ["a", "z"])  # equal KK and silver: login asc


class BetaPowerDayTests(unittest.TestCase):
    def test_beta_power_day_stays_without_the_guild_gate(self):
        season = Season(beta=True)
        season.state = season_state()
        season.write([
            rec(ts(2026, 12, 10, 12), players={"solo": {"gear": 240, "guild": None, "gs": 200, "active": True}}),
            rec(ts(2026, 12, 11, 11), players={"solo": {"gear": 260}}),
        ])
        summary, _ = season.build(now=ts(2026, 12, 11, 12), beta=True)
        row = next(r for r in summary["power_board"] if r["login"] == "solo")
        self.assertEqual(row["power_day"], 20)
