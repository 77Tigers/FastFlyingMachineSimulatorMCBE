import json
import unittest

from scripts import records


class RecordTable(unittest.TestCase):
    def test_the_readme_has_the_records_of_the_bank(self):
        text = (records.ROOT / "README.md").read_text(encoding="utf-8")
        entries = json.loads((records.ROOT / "flyers/bank/catalogue.json").read_text(encoding="utf-8"))["entries"]
        self.assertEqual(text, records.written(text, entries), "run python scripts/records.py")


if __name__ == "__main__":
    unittest.main()
