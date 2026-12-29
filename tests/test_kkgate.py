"""The player page emits Kampfkraft only while the player is in a guild (Season 1, 2026.12.29)."""
import json
import unittest

from test_analytics import Season, rec, season_state, ts


class PlayerPagePowerTests(unittest.TestCase):
    def test_unverified_players_get_no_power_row(self):
        season = Season()
        season.state = season_state()
        season.write([rec(ts(2026, 12, 10, 12))])
        _, out = season.build(now=ts(2026, 12, 11, 12))
        page_in = json.loads((out / "p" / "a.json").read_text("utf-8"))
        page_solo = json.loads((out / "p" / "solo.json").read_text("utf-8"))
        self.assertEqual(page_in["power"], 320)
        self.assertTrue(page_in["kk_verified"])
        self.assertIsNone(page_solo["power"])
        self.assertFalse(page_solo["kk_verified"])

    def test_beta_keeps_the_power_row(self):
        season = Season(beta=True)
        season.state = season_state()
        season.write([rec(ts(2026, 12, 10, 12))])
        _, out = season.build(now=ts(2026, 12, 11, 12), beta=True)
        page_solo = json.loads((out / "p" / "solo.json").read_text("utf-8"))
        self.assertEqual(page_solo["power"], 260)


class PowerDayTests(unittest.TestCase):
    def test_power_day_needs_a_guild_yesterday(self):
        season = Season()
        state = season_state()
        state["players"]["solo"] = {"name": "solo", "gs": 250, "gear": 262, "guild": "karni", "active": True}
        season.state = state
        season.write([
            rec(ts(2026, 12, 10, 9),
                players={"solo": {"gs": 250, "gear": 260, "guild": None},
                         "b": {"gs": 280, "gear": 290, "guild": "karni", "active": True}},
                board=[["solo", 250], ["b", 280]]),
            rec(ts(2026, 12, 11, 9),
                players={"solo": {"gs": 250, "gear": 262, "guild": "karni", "active": True},
                         "b": {"gs": 280, "gear": 292, "guild": "karni", "active": True}},
                board=[["solo", 250], ["b", 280]]),
        ])
        _, out = season.build(now=ts(2026, 12, 11, 12))
        summary = json.loads((out / "summary.json").read_text("utf-8"))
        rows = {r["login"]: r for r in summary["power_board"]}
        self.assertIsNone(rows["solo"]["power_day"])  # yesterday the stored gear was the AW value
        self.assertEqual(rows["solo"]["power"], 262)  # verified today
        self.assertEqual(rows["b"]["power_day"], 2)  # in the guild on both days: the real delta
