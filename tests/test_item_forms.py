import json
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from build import build, clean_item_forms

SAMPLE = Path(__file__).parent / "samples" / "item_forms.json"


class ItemFormsTest(unittest.TestCase):
    def setUp(self):
        self.sample = json.loads(SAMPLE.read_text("utf-8"))

    def test_only_item_fields_survive(self):
        extra = dict.fromkeys(("price", "id", "sellerLogin", "listedAt", "status"), "discard")
        row = self.sample["forms"][0]
        dirty = {**self.sample, **extra, "forms": [{**row, **extra, "stats": {**row["stats"], **extra}}]}
        self.assertEqual(clean_item_forms(dirty), {**self.sample, "forms": [row]})
        self.assertEqual(clean_item_forms(self.sample), self.sample)

    def test_bad_rows_are_dropped(self):
        row = self.sample["forms"][0]
        bad = [
            None, {**row, "tier": True}, {**row, "n": "2"}, {**row, "itemLevel": 1.0},
            {**row, "sockets": None}, {**row, "twoHanded": 1}, {**row, "slot": None},
            {**row, "mainAttribute": {}}, {**row, "stats": {**row["stats"], "armor": [1, False]}},
            {**row, "stats": {**row["stats"], "armor": [1]}},
            {key: value for key, value in row.items() if key != "form"},
        ]
        self.assertEqual(clean_item_forms({**self.sample, "forms": [*bad, row]})["forms"], [row])

    def test_bad_documents(self):
        for raw in (None, [], {}, {**self.sample, "version": True}, {**self.sample, "version": 2},
                    {**self.sample, "forms": {}}, {**self.sample, "generated": {"id": 1}}):
            with self.subTest(raw=type(raw)):
                self.assertIsNone(clean_item_forms(raw))

    def test_build_writes_cleaned_file_and_skips_bad_or_missing_input(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            out = root / "_site"
            output = out / "data" / "item_forms.json"
            source = root / "item_forms.json"
            row = self.sample["forms"][0]
            source.write_text(json.dumps({**self.sample, "forms": [{**row, "price": 100}]}), "utf-8")
            build(root / "data", out, season="season1", items=source)
            published = output.read_text("utf-8")
            self.assertEqual(json.loads(published), {**self.sample, "forms": [row]})
            self.assertEqual(published, json.dumps(json.loads(published), ensure_ascii=False, separators=(",", ":")))

            source.write_text("{", "utf-8")
            for path in (source, root / "missing.json"):
                with self.subTest(path=path.name), redirect_stdout(StringIO()) as log:
                    build(root / "data", out, season="season1", items=path)
                    self.assertFalse(output.exists())
                    self.assertTrue((out / "data" / "summary.json").exists())
                    self.assertEqual(len(log.getvalue().splitlines()), 1)
