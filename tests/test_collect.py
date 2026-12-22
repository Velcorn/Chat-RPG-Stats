"""Collector edges: requests, the run itself (skips, files), the watchlist's data and the User-Agent."""
import io
import json
import os
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stdout
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

from test_pipeline import member, snap

import build
import collect


class FakeSite:
    """Answers by path; a path mapped to an int raises that HTTP status, one mapped to an exception raises it."""

    def __init__(self, answers):
        self.answers, self.paths, self.requests = answers, [], 0

    def get(self, path):
        self.paths.append(path)
        self.requests += 1
        answer = self.answers[path]
        if isinstance(answer, int):
            raise urllib.error.HTTPError(collect.BASE + path, answer, "x", {}, io.BytesIO())
        if isinstance(answer, Exception):
            raise answer
        return answer


def answers(**extra):
    board = [{"login": "a", "gearScore": 100, "quests": 3, "silver": 500, "achievements": 7}]
    return {"/api/guilds": [{"login": "karni", "members": 2}, {"login": "leer", "members": 0}],
            "/api/guilds/karni": {"guild": {"name": "Karni"}, "members": [member("a", 100)]},
            **{f"/api/leaderboard?by={b}&limit=100": board for b in collect.BOARD_FIELDS},
            "/api/combat/history": [], "/api/combat?kompakt=true": [], "/api/channels": [],
            "/api/rules": {"questCooldownMinutes": 45}, "/api/players/a": {"displayName": "A"}, **extra}


# A last state whose profile of "a" still adds up to the board's 100: "a" is not due between the morning reads.
KEPT = {"watch": {"a": {"slots": {"HELMET": ["Helm", "h", 9, 50, 30, 20]}}}}


class SnapshotTests(unittest.TestCase):
    def test_requests_and_empty_guilds(self):
        site = FakeSite(answers())
        s = collect.snapshot(site, [], prev=KEPT)
        self.assertEqual(list(s["guilds"]), ["karni"])  # a guild without members costs no request
        self.assertEqual((site.requests, s["watch"], "days" in s), (7, {}, False))  # the top is not due

    def test_a_guild_without_members_but_with_a_treasury_is_read_for_its_boss_wins(self):
        site = FakeSite(answers(**{
            "/api/guilds": [{"login": "karni", "members": 2}, {"login": "solo", "members": 0, "treasurySilver": 5}],
            "/api/guilds/solo": {"guild": {"name": "Solo"}, "members": [], "boss": {"wins": 7, "losses": 1}}}))
        s = collect.snapshot(site, [], prev=KEPT)
        self.assertEqual(list(s["guilds"]), ["karni", "solo"])
        self.assertEqual(collect.state_from(s, {})["guilds"]["solo"]["boss_wins"], 7)

    def test_the_top_100_is_read_in_full_on_the_day_s_first_run(self):
        site = FakeSite(answers())
        s = collect.snapshot(site, [], top_day="2026-10-09")
        self.assertEqual(site.requests, 8)  # the board's one player included
        self.assertEqual((list(s["watch"]), s["days"]), (["a"], {"top": "2026-10-09"}))  # read like the watchlist

    def test_a_core_part_keeps_the_watchlist_profiles_it_does_not_read(self):
        # 0.23.0 to 0.26.0 dropped them: the page, built after the core part, had no gear for listed players
        prev = {"watch": {"fan": {"slots": {"HELMET": ["Helm", "h", 9, 5, 5, 5]}}, "gone": {"slots": {}}}}
        s = collect.snapshot(FakeSite(answers()), ["fan"], part="core", prev=prev)
        self.assertEqual(sorted(collect.state_from(s, prev)["watch"]), ["fan"])  # "gone" is off the list and the top

    def test_between_the_morning_reads_a_top_profile_is_read_when_its_gear_moved(self):
        moved = {"watch": {"a": {"slots": {"HELMET": ["Helm", "h", 9, 50, 30, 16]}}}}  # 96, the board says 100
        for prev, read in ((KEPT, []), (moved, ["a"]), ({}, ["a"])):  # no profile yet: read too
            site = FakeSite(answers())
            self.assertEqual(list(collect.snapshot(site, [], prev=prev)["watch"]), read, prev)

    def test_the_daily_reference_data_is_read_on_request_and_a_failing_page_costs_nothing(self):
        site = FakeSite(answers(**{"/api/guilds/first-kills": [{"level": 1}]}))
        day = {"first_kills": "2026-10-04"}
        s = collect.snapshot(site, [], daily=day, prev=KEPT)
        self.assertEqual((s["first_kills"], s["days"]), ([{"level": 1}], day))
        self.assertEqual(site.requests, 7 + 1)
        for name in day:
            self.assertNotIn(name, collect.snapshot(FakeSite(answers()), [], prev=KEPT))
        broken = collect.snapshot(FakeSite(answers(**{"/api/guilds/first-kills": 503})), [], daily=day, prev=KEPT)
        self.assertFalse({"first_kills", "days"} & set(broken))

    def test_watchlist_costs_one_request_each_and_skips_unknown_players(self):
        site = FakeSite(answers(**{"/api/players/sola": {"displayName": "Sola"}, "/api/players/weg": 404}))
        s = collect.snapshot(site, ["sola", "weg"], prev=KEPT)
        self.assertEqual(list(s["watch"]), ["sola"])
        self.assertEqual(site.requests, 9)

    def test_a_core_part_asks_no_profile_and_a_profiles_part_only_those(self):
        core = FakeSite(answers(**{"/api/players/sola": {"displayName": "Sola"}}))
        s = collect.snapshot(core, ["sola"], part="core", top_day="2026-10-09")
        self.assertEqual((core.requests, s["watch"], s["sweep"], s["top"]), (7, {}, {}, ["a"]))
        prev = collect.state_from(s, {})
        later = FakeSite(answers(**{"/api/players/sola": {"displayName": "Sola"}}))
        p = collect.snapshot(later, ["sola"], part="profiles", prev=prev, top_day="2026-10-09")
        # the watchlist, the board's top 100 ("a") and nobody else: the guild's only member is on the board
        self.assertEqual((later.requests, sorted(p["watch"]), p["days"]), (2, ["a", "sola"], {"top": "2026-10-09"}))
        self.assertEqual((p["fights"], p["boards"]), ([], {}))

    def test_the_active_players_off_the_board_are_read_in_slices(self):
        names = [f"p{i:02d}" for i in range(7)]
        page = {"guild": {"name": "Karni"},
                "members": [member(n, 100) for n in names] + [member("old", 1, active=False)]}
        profiles = {f"/api/players/{n}": {"attack": 1, "defense": 2, "support": 3} for n in names}
        site = FakeSite(answers(**{"/api/guilds/karni": page, **profiles, "/api/players/p01": 404}))
        one = collect.snapshot(site, ["p00"])  # 6 candidates (the board has "a", the list p00): one slice is one
        self.assertEqual((one["sweep"], one["sweep_after"]), ({}, "p01"))  # profile; a 404 is skipped
        two = collect.snapshot(site, ["p00"], sweep_after="p01")
        self.assertEqual((list(two["sweep"]), two["sweep_after"]), (["p02"], "p02"))
        self.assertEqual(collect.sweep_batch(names, "p03", runs=3), ["p04", "p05", "p06"])
        self.assertEqual(collect.sweep_batch(names, "p05", runs=3), ["p06", "p00", "p01"])
        self.assertEqual(collect.sweep_batch(names, "", runs=60), ["p00"])

    def test_a_failing_profile_ends_the_sweep_but_not_the_run(self):
        page = {"guild": {"name": "Karni"}, "members": [member(n, 100) for n in ("x1", "x2", "x3")]}
        profile = {"attack": 1, "defense": 2, "support": 3}
        site = FakeSite(answers(**{"/api/guilds/karni": page, "/api/players/x1": profile, "/api/players/x2": 503,
                                   "/api/players/x3": profile}))
        s = collect.snapshot(site, [])
        self.assertEqual((list(s["sweep"]), s["sweep_after"]), (["x1"], "x1"))
        self.assertIn("/api/rules", site.paths)

    def test_a_fight_detail_page_that_is_gone_is_skipped(self):
        fights = {"/api/combat/history": [{"id": 6}, {"id": 5}], "/api/combat/history/6": {"fighters": []}}
        s = collect.snapshot(FakeSite(answers(**fights, **{"/api/combat/history/5": 404})), [], prev=KEPT)
        self.assertEqual(list(s["details"]), [6])
        with self.assertRaises(urllib.error.HTTPError):
            collect.snapshot(FakeSite(answers(**fights, **{"/api/combat/history/5": 500})), [], prev=KEPT)

    def test_an_unreachable_daily_page_costs_nothing(self):
        site = FakeSite(answers(**{"/api/guilds/first-kills": urllib.error.URLError("weg")}))
        s = collect.snapshot(site, [], daily={"first_kills": "2026-10-04"}, prev=KEPT)
        self.assertFalse({"first_kills", "days"} & set(s))

    def test_a_failing_top_profile_ends_the_top_read_without_marking_the_day(self):
        day = "2026-10-09"
        gone = collect.snapshot(FakeSite(answers(**{"/api/players/a": 404})), [], top_day=day)
        self.assertEqual((gone["watch"], gone["days"]), ({}, {"top": day}))  # a missing player: the read is complete
        for error in (503, urllib.error.URLError("weg")):
            s = collect.snapshot(FakeSite(answers(**{"/api/players/a": error})), [], top_day=day)
            self.assertEqual((s["watch"], "days" in s), ({}, False), error)  # read again on the next run

    def test_an_unreachable_profile_ends_the_sweep(self):
        page = {"guild": {"name": "Karni"}, "members": [member(n, 100) for n in ("x1", "x2")]}
        for error in (503, urllib.error.URLError("weg")):
            site = FakeSite(answers(**{"/api/guilds/karni": page, "/api/players/x1": error}))
            s = collect.snapshot(site, [], prev=KEPT)
            self.assertEqual((s["sweep"], "sweep_after" in s), ({}, False), error)  # the same slice next run

    def test_other_http_errors_are_raised(self):
        with self.assertRaises(urllib.error.HTTPError):
            collect.snapshot(FakeSite(answers(**{"/api/players/sola": 500})), ["sola"])

    def test_only_get_requests_with_an_honest_user_agent(self):
        seen = {}

        class Resp(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

        def fake_urlopen(req, timeout):
            seen["method"], seen["agent"], seen["url"] = req.get_method(), req.get_header("User-agent"), req.full_url
            return Resp(b'{"ok": true}')

        with mock.patch("urllib.request.urlopen", fake_urlopen), mock.patch("time.sleep") as sleep:
            site = collect.Site(pause=2)
            self.assertEqual(site.get("/api/rules"), {"ok": True})
            site.get("/api/rules")
        self.assertEqual(seen["method"], "GET")
        self.assertIn("Chat-RPG-Stats", seen["agent"])
        self.assertIn("github.com/", seen["agent"])
        sleep.assert_called_once_with(2)  # a pause between requests, none before the first

    def test_user_agent_names_the_repo_it_runs_in(self):
        with mock.patch.dict(os.environ, {"GITHUB_REPOSITORY": "someone/fork"}):
            self.assertIn("github.com/someone/fork", collect.user_agent())


class StateTests(unittest.TestCase):
    def test_watch_data_and_players_only_known_from_the_watchlist(self):
        watch = {"sola": {"displayName": "Sola", "attack": 5, "defense": 6, "support": 7, "silver": 42,
                          "survivalPercent": 80, "life": 3, "achievementsUnlocked": 2, "stats": {"fights": 4},
                          "guild": {"login": "karni"}}}
        s = snap({"karni": [member("a", 100)]}, watch=watch)
        prev = {"players": {"sola": {"gear": 50, "name": "Sola", "guild": None}}}
        state = collect.state_from(s, prev)
        self.assertEqual(state["watch"]["sola"], {"survival": 80, "life": 3, "ach": 2, "stats": {"fights": 4},
                                                  "slots": {}})
        self.assertEqual(state["details"]["sola"]["atk"], 5)
        self.assertEqual(state["players"]["sola"]["gear"], 50)  # the last known gear stays
        self.assertEqual(state["players"]["sola"]["guild"], "karni")

    def test_every_ranking_keeps_the_value_it_ranks_by(self):
        s = snap({"karni": [member("a", 100)]}, board=[("a", 100, 1, 2, 3)])
        state = collect.state_from(s, {})
        self.assertEqual(state["boards"], {"gear": [["a", 100]]})

    def test_a_core_and_a_profiles_part_make_the_state_of_a_full_run(self):
        watch = {"a": {"displayName": "A", "attack": 5, "defense": 6, "support": 7, "silver": 42,
                       "survivalPercent": 80, "life": 3, "achievementsUnlocked": 2, "stats": {"fights": 4}}}
        s = snap({"karni": [member("a", 100), member("b", 50), member("c", 40)]}, board=[("a", 100, 1, 2, 3)],
                 watch=watch)
        s["top"], s["sweep_after"] = ["a"], "c"
        full = collect.state_from(s, {})
        core = collect.state_from({**s, "watch": {}, "sweep": {}, "top": ["a"]}, {})
        self.assertEqual((core["players"]["b"].get("gs"), core["watch"]), (None, {}))
        merged = collect.profiles_state({"watch": s["watch"], "sweep": s["sweep"], "fights": [], "boards": {},
                                         "sweep_after": "c"}, core)
        for key in ("players", "details", "watch", "sweep_after", "boards", "guilds"):
            self.assertEqual(merged[key], full[key], key)
        self.assertEqual(merged["players"]["a"]["gs"], 100)  # on the board: the board's own score, not 5 + 6 + 7
        self.assertEqual(merged["players"]["b"]["gs"], 50)
        rec = collect.record({"fights": [], "details": {}}, core, merged, 5)
        self.assertEqual(sorted(rec), ["details", "players", "t", "watch"])  # only profile data changed

    def test_the_board_split_without_upgrades_is_replaced_by_the_profile_slots(self):
        slots = [{"slot": "HELMET", "label": "Helm", "item": {"name": "h", "tier": 9, "attack": 60, "defense": 30,
                                                              "support": 10}}]
        watch = {"a": {"displayName": "A", "attack": 60, "defense": 30, "support": 10, "slots": slots}}
        s = snap({"karni": [member("a", 100)]}, board=[("a", 100, 40, 30, 10)], watch=watch)
        s["top"] = ["a"]
        first = collect.state_from(s, {})
        later = collect.state_from({**s, "watch": {}}, first)  # a later run: only the board, which lacks upgrades
        self.assertEqual([later["details"]["a"][k] for k in ("atk", "def", "sup")], [60, 30, 10])
        moved = snap({"karni": [member("a", 104)]}, board=[("a", 104, 44, 30, 10)])
        moved["top"] = ["a"]
        self.assertEqual(collect.state_from(moved, first)["details"]["a"]["atk"], 44)  # the gear moved: the board

    def test_board_player_without_a_guild(self):
        s = snap({"karni": [member("a", 100)]}, board=[("solo", 80, 1, 2, 3)])
        state = collect.state_from(s, {})
        self.assertEqual(state["players"]["solo"]["guild"], None)
        self.assertEqual(state["players"]["solo"]["gear"], 80)
        self.assertEqual(state["boards"]["gear"], [["solo", 80]])

    def test_guild_boss_totals(self):
        s = snap({"karni": [member("a", 100)]})
        s["guilds"]["karni"]["boss"] = {"wins": 3, "losses": 1, "averageGear": 248}
        g = collect.state_from(s, {})["guilds"]["karni"]
        self.assertEqual(g["boss_gear"], 248)

    def test_the_boss_recommendations_come_from_the_compendium_and_survive_junk(self):
        page = {"bosses": [{"name": "Mel", "recommendedGear": 470}, {"name": "Neu", "recommendedGear": 0}, "x",
                           {"recommendedGear": 5}]}
        self.assertEqual(collect.boss_rec_state(page), {"Mel": 470})
        self.assertEqual((collect.boss_rec_state([]), collect.boss_rec_state(None)), ({}, {}))
        kept = {"boss_rec": {"Mel": 470}}
        s = collect.snapshot(FakeSite(answers()), [], prev=KEPT)
        self.assertEqual(collect.state_from(s, kept)["boss_rec"], {"Mel": 470})  # not read today: kept

    def test_first_kills_keep_what_the_page_says_and_survive_junk(self):
        rows = [{"bossName": "B", "level": 1, "guildLogin": "karni", "guildName": "Karni", "at": "t",
                 "bossOrder": 2}, 5]
        self.assertEqual(collect.first_kills_state(rows), [["B", 1, "karni", "Karni", "t", 2]])
        self.assertEqual(collect.first_kills_state(None), [])

    def test_changed_ignores_equal_entries_and_keeps_new_ones_whole(self):
        old = {"a": {"x": 1, "y": 2}, "b": {"x": 1}}
        new = {"a": {"x": 1, "y": 3}, "b": {"x": 1}, "c": {"x": 9}}
        self.assertEqual(collect.changed(old, new), {"a": {"y": 3}, "c": {"x": 9}})


class MainTests(unittest.TestCase):
    def run_main(self, *, now, snapshot=None, args=(), data=None):
        data = data or Path(tempfile.mkdtemp())
        out = Path(tempfile.mkdtemp()) / "out"
        patches = [mock.patch.object(collect, "datetime", mock.Mock(now=lambda tz: now)),
                   mock.patch.object(collect, "Site", lambda: mock.Mock(requests=7)),
                   mock.patch.object(collect, "snapshot", snapshot or (
                       lambda site, wl, after=0, daily=None, sweep_after="", top_day="", part="all", prev=None:
                       snap({"karni": [member("a", 100)]}))),
                   mock.patch("sys.argv", ["collect.py", "--data", str(data), "--watchlist", str(data / "none.txt"),
                                           *args]),
                   mock.patch.dict(os.environ, {"GITHUB_OUTPUT": str(out)})]
        for p in patches:
            p.start()
        try:
            with redirect_stdout(io.StringIO()) as printed:
                code = collect.main()
        finally:
            mock.patch.stopall()
        return code, data, out, printed.getvalue()

    NOON = datetime(2026, 9, 30, 12, 0, tzinfo=collect.BERLIN)
    NIGHT = datetime(2026, 9, 30, 3, 0, tzinfo=collect.BERLIN)

    def test_run_writes_the_day_file_state_and_output(self):
        code, data, out, _ = self.run_main(now=self.NOON)
        self.assertEqual(code, 0)
        lines = (data / "days" / "2026-09-30.jsonl").read_text().splitlines()
        self.assertEqual(len(lines), 1)
        self.assertEqual(json.loads(lines[0])["t"], int(self.NOON.timestamp()))
        self.assertEqual(json.loads((data / "state.json").read_text())["players"]["a"]["gear"], 100)
        self.assertEqual(out.read_text(), "collected=true\n")
        self.assertFalse((data / "state.json.tmp").exists())

    def test_the_reference_data_is_asked_for_once_a_day_each(self):
        asked = []

        def fake(site, wl, after=0, daily=None, sweep_after="", top_day="", part="all", prev=None):
            asked.append(daily)
            got = {n: [] for n in daily}
            return {**snap({"karni": [member("a", 100)]}), **got, "days": dict(daily)}

        _, data, _, _ = self.run_main(now=self.NOON, snapshot=fake)
        self.run_main(now=self.NOON, snapshot=fake, data=data)
        day = "2026-09-30"
        self.assertEqual(asked, [{"first_kills": day, "compendium": day}, {}])

    def test_a_profiles_part_without_a_state_does_nothing(self):
        code, data, _, printed = self.run_main(now=self.NOON, args=("--part", "profiles"))
        self.assertEqual(code, 0)
        self.assertIn("Noch kein Stand", printed)
        self.assertFalse((data / "state.json").exists() or (data / "days").exists())

    def test_second_run_appends_and_reads_the_state(self):
        _, data, _, _ = self.run_main(now=self.NOON)
        with mock.patch("sys.argv", ["collect.py", "--data", str(data), "--watchlist", str(data / "none.txt")]), \
                mock.patch.object(collect, "datetime", mock.Mock(now=lambda tz: self.NOON)), \
                mock.patch.object(collect, "Site", lambda: mock.Mock(requests=7)), \
                mock.patch.object(collect, "snapshot",
                                  lambda site, wl, after=0, daily=None, sweep_after="", top_day="", part="all",
                                  prev=None: snap({"karni": [member("a", 105)]})), \
                redirect_stdout(io.StringIO()):
            collect.main()
        lines = (data / "days" / "2026-09-30.jsonl").read_text().splitlines()
        self.assertEqual(json.loads(lines[1])["players"], {"a": {"gear": 105, "gs": 105}})

    def test_a_profiles_part_is_marked_in_the_day_file(self):
        _, data, _, _ = self.run_main(now=self.NOON)
        self.run_main(now=self.NOON, args=("--part", "profiles"), data=data)
        lines = (data / "days" / "2026-09-30.jsonl").read_text().splitlines()
        self.assertEqual([json.loads(line).get("part") for line in lines], [None, "profiles"])

    @mock.patch.dict(collect.STARTS, {"season1": 0})
    def test_season1_parts_start_fresh_without_touching_beta(self):
        _, data, _, _ = self.run_main(now=self.NOON)
        beta = data / "state.json"
        old = {**json.loads(beta.read_text()), "fight_last": 834, "detail_last": 834, "sweep_after": "z",
               "first_kills": [["old"]], "boss_rec": {"old": 100}, "watch": {"old": {}},
               "days": {name: "2026-09-30" for name in (*collect.DAILY, "top")}}
        beta.write_text(json.dumps(old))
        beta_day = data / "days" / "2026-09-30.jsonl"
        original_history = beta_day.read_bytes()
        fixture = {**snap({"karni": [member("a", 100)]}), "fights": [{"id": 1}], "details": {1: {}}}
        snapshot = mock.Mock(return_value=fixture)
        self.run_main(now=self.NOON, args=("--season", "season1", "--part", "core"), data=data, snapshot=snapshot)
        _, _, after, daily, sweep, top, part, previous = snapshot.call_args.args
        self.assertEqual((after, sweep, top, part, previous), (0, "", "2026-09-30", "core", {}))
        self.assertEqual(daily, dict.fromkeys(collect.DAILY, "2026-09-30"))
        season1 = data / "collections" / "season1"
        fresh = json.loads((season1 / "state.json").read_text())
        self.assertEqual((fresh["fight_last"], fresh["detail_last"]), (1, 1))
        self.assertEqual((fresh["first_kills"], fresh["boss_rec"], fresh["watch"]), ([], {}, {}))
        self.run_main(now=self.NOON, args=("--season", "season1", "--part", "profiles"),
                      data=data, snapshot=snapshot)
        self.assertEqual(snapshot.call_args.args[-1], fresh)
        lines = (season1 / "days" / "2026-09-30.jsonl").read_text().splitlines()
        self.assertEqual([json.loads(line).get("part") for line in lines], [None, "profiles"])
        self.assertEqual(json.loads(beta.read_text()), old)
        self.assertEqual(beta_day.read_bytes(), original_history)

    def test_a_season_is_not_collected_before_it_starts(self):
        snapshot = mock.Mock()
        start = datetime.fromtimestamp(collect.STARTS["season1"], collect.BERLIN)
        code, data, out, printed = self.run_main(now=start - timedelta(minutes=1), args=("--season", "season1"),
                                                 snapshot=snapshot)
        self.assertEqual(code, 0)
        snapshot.assert_not_called()
        self.assertFalse((data / "collections").exists())
        self.assertFalse(out.exists())
        self.assertIn("noch nicht begonnen", printed)
        self.run_main(now=start, args=("--season", "season1"), data=data, snapshot=mock.Mock(
            return_value=snap({"karni": [member("a", 100)]})))
        self.assertTrue((data / "collections" / "season1" / "state.json").exists())

    def test_it_collects_at_night_too(self):
        _, data, out, _ = self.run_main(now=self.NIGHT)
        self.assertTrue((data / "state.json").exists())
        self.assertTrue(out.exists())

    def test_site_down_skips_the_run_without_failing(self):
        def down(site, wl, after=0, daily=None, sweep_after="", top_day="", part="all", prev=None):
            raise TimeoutError("timed out")

        code, data, out, printed = self.run_main(now=self.NOON, snapshot=down)
        self.assertEqual(code, 0)
        self.assertFalse((data / "state.json").exists())
        self.assertFalse(out.exists())
        self.assertIn("übersprungen", printed)


if __name__ == "__main__":
    unittest.main()


# Shapes of the Season 1 API (read 09.12.2026 before the start): the board keeps attack/defense/support as a mapping,
# the profile has class, specialization, five stats and pieces with item level and rarity; guild pages have buildings.
S1_ROW = {"login": "a", "gearScore": 3, "attack": 0, "defense": 0, "support": 3, "silver": 717, "quests": 3,
          "achievements": 9, "equippedPieces": 2, "level": 5}
S1_PROFILE = {"displayName": "A", "level": 5, "playerClass": "SCHURKE", "spec": "MEUCHELN", "averageItemLevel": 1,
              "attributes": {"strength": 0, "agility": 0, "intellect": 5, "stamina": 3, "armor": 0},
              "silver": 717, "life": 106, "survivalPercent": 0, "achievementsUnlocked": 9, "stats": {"fights": 0},
              "slots": [{"slot": "WEAPON", "label": "Waffe", "item": {
                  "name": "hölzerner Stab", "itemLevel": 1, "rarity": "GEWOEHNLICH", "strength": 0, "agility": 0,
                  "intellect": 5, "stamina": 3, "armor": 0, "setId": None, "mainAttribute": "INTELLIGENZ",
                  "weaponType": "STAB", "armorType": None, "durability": 100, "bound": False, "tier": 1}},
                  {"slot": "HELMET", "label": "Helm", "item": None}]}


def s1_answers(**extra):
    return answers(**{**{f"/api/leaderboard?by={b}&limit=100": [S1_ROW] for b in collect.BOARD_FIELDS},
                      "/api/players/a": S1_PROFILE, **extra})


class Season1Tests(unittest.TestCase):
    def test_the_gear_score_of_a_profile_is_the_sum_of_the_five_stats(self):
        partial = {**S1_PROFILE, "attributes": {"strength": 4}}
        self.assertEqual(collect.profile_scores({"watch": {"a": S1_PROFILE}, "sweep": {"b": partial}}), {"a": 8})

    def test_class_digest_counts_fighters_and_fallen_without_names(self):
        details = {"a": {"cls": "MAGIER", "spec": "FEUER"}, "b": {"cls": "KRIEGER", "spec": "SCHUTZ"}}
        fight = {"fighters": [
            {"login": "a", "playerClass": "PRIESTER", "spec": None, "alive": True},
            {"login": "B", "alive": False, "gold": "+3 Gold 5 Silber", "damage": 15, "damageTaken": 20},
            {"login": "unknown", "alive": True},
            {"login": "b", "playerClass": None, "alive": True, "gold": "invalid", "healing": 2, "boosted": 4},
            {"login": "late", "lootEligible": False, "alive": False},  # no loot is still a fighter
        ]}
        expected = {"PRIESTER/": [1, 0, 0, 0, 0, 0, 0, 0], "KRIEGER/SCHUTZ": [2, 1, 305, 1, 15, 20, 2, 4],
                    "?/": [2, 1, 0, 0, 0, 0, 0, 0]}
        self.assertEqual(collect.class_digest(fight, details), expected)
        self.assertIsNone(collect.class_digest({}, details))
        current = {key: {} for key in ("players", "guilds", "channels", "rules", "watch", "boards")}
        current["details"] = details
        rec = collect.record({"fights": [], "details": {1: fight}}, {}, current, 1)
        self.assertEqual(rec["fightx"][1]["cx"], expected)

    def test_a_profile_keeps_class_stats_and_pieces(self):
        s = collect.snapshot(FakeSite(s1_answers()), [], top_day="2026-12-09")
        cur = collect.state_from(s, {})
        self.assertEqual(cur["details"]["a"], {
            "atk": 0, "def": 0, "sup": 3, "silver": 717, "quests": 3, "ach": 9, "pieces": 2, "lvl": 5,
            "cls": "SCHURKE", "spec": "MEUCHELN", "attrs": [0, 0, 5, 3, 0], "ilvl": 1, "life": 106, "sv": 0})
        w = cur["watch"]["a"]
        self.assertNotIn("slots", w)  # the Beta layout would read None as attack, defense and support
        self.assertEqual(w["items"], {"WEAPON": ["hölzerner Stab", 1, "GEWOEHNLICH", 0, 0, 5, 3, 0, None,
                                                 "INTELLIGENZ", "STAB", 100, 0]})
        self.assertEqual(w["fp"], [3, 0, 0, 3, 2])

    def test_a_beta_profile_gets_no_season_1_fields(self):
        self.assertEqual(collect.profile_details({"attack": 5, "level": 3}), {})
        self.assertNotIn("items", collect.watch_entry({"slots": [{"slot": "HELMET", "item": {"attack": 5}}]}))

    def test_a_top_profile_is_read_again_only_when_its_board_entry_moved(self):
        first = collect.snapshot(FakeSite(s1_answers()), [], top_day="2026-12-09")
        prev = collect.state_from(first, {})
        site = FakeSite(s1_answers())
        self.assertEqual(collect.snapshot(site, [], prev=prev)["watch"], {})  # unchanged: no profile request
        moved = s1_answers(**{f"/api/leaderboard?by={b}&limit=100": [{**S1_ROW, "equippedPieces": 3}]
                              for b in collect.BOARD_FIELDS})
        self.assertEqual(list(collect.snapshot(FakeSite(moved), [], prev=prev)["watch"]), ["a"])

    def test_the_profiles_part_sees_the_same_board_entry_as_the_core_part(self):
        core = collect.snapshot(FakeSite(s1_answers()), [], top_day="2026-12-09", part="core")
        prev = collect.state_from(core, {})
        prev = collect.profiles_state(collect.snapshot(FakeSite(s1_answers()), [], top_day="2026-12-09",
                                                       part="profiles", prev=prev), prev)
        again = collect.snapshot(FakeSite(s1_answers()), [], part="profiles", prev=prev)
        self.assertEqual(again["watch"], {})

    def test_between_the_morning_reads_at_most_top_reads_profiles_are_read(self):
        rows = [{**S1_ROW, "login": f"p{i:03}"} for i in range(collect.TOP_READS + 5)]
        site = FakeSite(s1_answers(**{f"/api/leaderboard?by={b}&limit=100": rows for b in collect.BOARD_FIELDS},
                                   **{f"/api/players/p{i:03}": S1_PROFILE for i in range(len(rows))}))
        self.assertEqual(len(collect.snapshot(site, [], prev={})["watch"]), collect.TOP_READS)

    def test_a_boss_is_open_until_any_guild_beat_it(self):
        def page(*rows):
            return {"boss": {"bosses": [{"name": n, "nextRecommendedGear": r, "highestWon": w} for n, r, w in rows]}}
        got = collect.bosses_state([page(("Mel", 470, 1), ("Kok", 720, 0), ("Zeit", 880, 0)),
                                    page(("Mel", 470, 0), ("Kok", 720, 1), ("Zeit", 880, 0)), {"boss": None}])
        self.assertEqual(list(got.items()), [("Mel", [470, True]), ("Kok", [720, True]), ("Zeit", [880, False])])
        self.assertEqual(build.open_boss(got), ["Zeit", 880])
        self.assertIs(build.open_boss({"Mel": [470, True]}), False)
        self.assertIsNone(build.open_boss(None))

    def test_a_guild_keeps_its_buildings_and_tax(self):
        page = {"guild": {"name": "Karni", "tax": "1 Gold 5 Silber"}, "members": [],
                "buildings": [{"key": "WERKSTATT", "level": 0}, {"key": "KONTOR", "level": 2}]}
        g = collect.guild_state(page)
        self.assertEqual((g["tax"], g["buildings"]), (105, {"WERKSTATT": 0, "KONTOR": 2}))
        self.assertNotIn("buildings", collect.guild_state({"guild": {}}))
