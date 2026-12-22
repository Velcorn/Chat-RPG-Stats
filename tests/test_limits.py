import unittest

from build import History, value_at
from limits import best_step, boss_limits, mark_guild_only, pools


class BossLimitsTest(unittest.TestCase):
    def test_suffix_means_and_ties(self):
        self.assertEqual(pools([20] * 99), [])
        self.assertEqual(pools([20] * 99 + [10, 10, 5]), [[0, 102, 2005 / 102], [10, 101, 2000 / 101]])

    def test_best(self):
        steps = [[0, 300, 0.99], [10, 200, 1], [20, 150, 1.10], [30, 100, 1.2]]
        self.assertEqual(best_step(steps), [20, 150, 1.10, "sure"])
        self.assertEqual(best_step(steps[:2]), [10, 200, 1, "open"])
        self.assertEqual(best_step(steps[:1]), [0, 300, 0.99, "risky"])
        self.assertIsNone(best_step([]))
        self.assertEqual(best_step([[0, 300, 1.2], [10, 200, 1.3]], 10), [10, 200, 1.3, "sure"])

    def test_only_the_guild_fights_until_the_first_win(self):
        rows = [({"outcome": o, "endedAt": f"2026-12-22T1{i}:00:00Z"}, {})
                for i, o in enumerate(("DEFEAT", "VICTORY", "DEFEAT", "VICTORY"))]
        self.assertEqual([d.get("go") for _, d in mark_guild_only(rows)], [True, True, None, None])
        self.assertEqual([d.get("go") for _, d in mark_guild_only(rows[:1])], [True])

    def setUp(self):
        self.state = {"boss_rec": {"Boss": 100},
                      "players": {str(i): {"active": True, "gear": 110} for i in range(100)}}
        self.state["players"]["idle"] = {"active": False, "gear": 500}

    def rows(self, digests):
        players = {"a": {"gear": 100, "active": True, "guild": "one"},
                   "b": {"gear": 300, "active": True, "guild": "two"},
                   "c": {"gear": 500, "active": False, "guild": "one"}}
        fights = [{"kind": "BOSS", "name": "Boss", "id": i, "channel": "one", "outcome": "VICTORY",
                   "fighters": 30, "endedAt": f"1970-01-01T00:00:{i:02}Z"} for i in range(1, len(digests) + 1)]
        extra = {i: {"rec": 100, "min": 100, "gg": 200, **d} for i, d in enumerate(digests, 1)}
        h = History([{"t": 1, "players": players, "fights": fights[::-1], "fightx": extra},
                     {"t": 50, "players": {"a": {"gear": 500, "guild": "two"}}}])
        return boss_limits(self.state, h, value_at)

    def test_guild_pool_at_end_and_fallback(self):
        row, = self.rows([{"go": True, "gg": 100}] * 3)
        self.assertTrue(row["beaten"])
        self.assertEqual(row["factor"], 1)
        self.assertEqual((row["best"], row["tried"]), ([100, 100, 1.1, "sure"], 100))
        self.assertEqual(row["fights"][0], [3, "one", 100, 30, None, 100, 1, True, True])
        self.assertEqual(boss_limits({}, History([]), value_at), [])

    def test_last_ten_usable_are_independent_of_table(self):
        row, = self.rows([{"gg": 200 * i} for i in range(1, 12)] + [{"rec": 200}, {"min": 0}, {"gg": None}])
        self.assertEqual(row["sample"], 10)
        self.assertEqual(row["factor"], 6.5)
        self.assertEqual([r[0] for r in row["fights"]], list(range(14, 4, -1)))
        self.assertIsNone(row["fights"][0][6])
        self.assertEqual(row["fights"][2][6], 1)

    def test_too_few_and_unbeaten(self):
        row, = self.rows([{}, {}, {"min": 301}])
        self.assertEqual(row["sample"], 2)
        self.assertFalse(row["steps"])
        self.assertIsNone(row["best"])
        self.state["bosses"] = {"Other": [None, True], "Boss": [100, False]}
        other, row = self.rows([{}] * 3)
        self.assertEqual(other["name"], "Other")
        self.assertFalse(row["beaten"])
        self.assertFalse(row["steps"])
        self.assertIsNone(row["best"])
        self.assertEqual(len(row["fights"]), 3)
