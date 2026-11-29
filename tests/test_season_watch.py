import io
import json
import unittest
import urllib.error
from contextlib import chdir, redirect_stdout
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import season_watch


def beta_responses():
    return {
        "leaderboard": [{"attack": 0, "defense": 0, "support": 0, "level": 1, "gearScore": 0}],
        "rules": {"combat": {"old": True}, "gameHours": []},
        "combat_history": [],
    }


class SeasonWatchTests(unittest.TestCase):
    def test_fingerprint(self):
        responses = beta_responses()
        responses["leaderboard"].append({"gearScore": 5, "level": 3, "items": [{"rarity": "rare"}]})
        responses["combat_history"] = [{"id": 1}]
        fp = season_watch.fingerprint(responses)
        self.assertEqual(fp, {
            "leaderboard": {
                "keys": ["[].attack", "[].defense", "[].gearScore", "[].items", "[].items[].rarity", "[].level",
                         "[].support"],
                "entries": 2,
                "progressed": 1,
            },
            "rules": {"keys": ["combat", "gameHours"]},
            "combat_history": {"keys": ["[].id"], "entries": 1},
        })

    def test_old_shape(self):
        responses = beta_responses()
        previous = season_watch.fingerprint(responses)
        self.assertFalse(season_watch.launched(None, previous))
        responses["rules"]["combat"] = {"new": True}
        responses["leaderboard"] *= 2
        self.assertFalse(season_watch.launched(previous, season_watch.fingerprint(responses)))

    def test_independent_launch_signals(self):
        previous = season_watch.fingerprint(beta_responses())
        for endpoint, key, value in (
            ("leaderboard", "class", "Mage"),
            ("rules", "classes", {}),
            ("leaderboard", "level", 2),
            ("leaderboard", "gearScore", 1),
            ("combat_history", "id", 1),
        ):
            with self.subTest(endpoint=endpoint, key=key):
                responses = beta_responses()
                if endpoint == "leaderboard":
                    responses[endpoint][0][key] = value
                elif endpoint == "rules":
                    responses[endpoint][key] = value
                else:
                    responses[endpoint] = [{key: value}]
                self.assertTrue(season_watch.launched(previous, season_watch.fingerprint(responses)))

    def test_run_keeps_first_raw_samples_and_only_updates_on_signal(self):
        responses = beta_responses()
        baseline = Path("watch/season_watch.json")
        samples = Path("watch/season1_samples")
        report = Path("report.md")

        def fetch(endpoint, accept):
            self.assertEqual(accept, "application/json")
            return next(json.dumps(responses[name]).encode() for name, path in season_watch.ENDPOINTS.items()
                        if path == endpoint) + b" "

        with (
            TemporaryDirectory() as tmp, chdir(tmp), patch("sys.argv", ["season_watch", "--report", str(report)]),
            patch.object(season_watch.Site, "fetch", side_effect=fetch) as request, redirect_stdout(io.StringIO()),
        ):
            self.assertEqual(season_watch.main(), 0)
            original = baseline.read_bytes()
            self.assertEqual([call.args[0] for call in request.call_args_list], list(season_watch.ENDPOINTS.values()))
            self.assertFalse(report.exists())
            responses["leaderboard"] *= 2
            season_watch.main()
            self.assertEqual(baseline.read_bytes(), original)

            responses["rules"]["classes"] = []
            season_watch.main()
            self.assertIn("`/api/rules` (neu)", report.read_text())
            saved = json.loads(baseline.read_bytes())
            self.assertEqual(datetime.fromisoformat(saved.pop("launched")).utcoffset(), timedelta(0))
            self.assertEqual(saved, season_watch.fingerprint(responses))
            first_rules = b'{"combat": {"old": true}, "gameHours": [], "classes": []} '
            self.assertEqual((samples / "rules.json").read_bytes(), first_rules)
            self.assertEqual(sorted(p.name for p in samples.iterdir()), sorted(f"{n}.json" for n in responses))

    def test_run_skips_checks_and_writes_after_launch(self):
        baseline = Path("watch/season_watch.json")
        report = Path("report.md")
        saved = dict(season_watch.fingerprint(beta_responses()), launched="2026-11-29T12:00:00+00:00")
        original = json.dumps(saved).encode()
        with (
            TemporaryDirectory() as tmp, chdir(tmp), patch("sys.argv", ["season_watch", "--report", str(report)]),
            patch.object(season_watch.Site, "fetch") as request, redirect_stdout(io.StringIO()) as output,
        ):
            baseline.parent.mkdir()
            baseline.write_bytes(original)
            self.assertEqual(season_watch.main(), 0)
            request.assert_not_called()
            self.assertIn("bereits gespeichert", output.getvalue())
            self.assertFalse(report.exists())
            self.assertEqual(list(baseline.parent.iterdir()), [baseline])
            self.assertEqual(baseline.read_bytes(), original)

    def test_unreachable_is_quiet(self):
        with (TemporaryDirectory() as tmp, chdir(tmp), patch("sys.argv", ["season_watch"]),
              patch.object(season_watch.Site, "fetch", side_effect=urllib.error.URLError("offline")),
              redirect_stdout(io.StringIO()) as output):
            self.assertEqual(season_watch.main(), 0)
            self.assertEqual(output.getvalue(), "")
            self.assertFalse(Path("data").exists())
