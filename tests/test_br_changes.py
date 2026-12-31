"""BR change history and matchmaking BR."""
import json, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import br_lineups as br


def raw(uid, ground_br, kind="medium_tank"):
    return {"identifier": uid, "country": "ussr", "vehicle_type": kind,
            "realistic_ground_br": ground_br, "realistic_br": ground_br}


class ChangeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        patcher = mock.patch.object(br, "CACHE_FILE", Path(tmp.name) / "vehicles_all.json")
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_diff_and_history_kept_when_nothing_changes(self):
        old = [raw("a", 5.7), raw("b", 6.7), raw("gone", 1.0)]
        new = [raw("a", 6.0), raw("b", 6.7), raw("added", 2.0)]
        br.record_br_changes(old, new)
        br.record_br_changes(new, new)
        data = br.load_br_changes()
        self.assertEqual([(c["id"], c["old"], c["new"]) for c in data["changes"]], [("a", 5.7, 6.0)])

    def test_missing_or_corrupt_history(self):
        self.assertIsNone(br.load_br_changes())
        br.changes_file().write_text(json.dumps({"date": "x", "changes": 1}))
        self.assertIsNone(br.load_br_changes())

    def test_refresh_records_changes(self):
        br.CACHE_FILE.write_text(json.dumps([raw("a", 5.7)]))
        with mock.patch.object(br, "CACHE_DIR", br.CACHE_FILE.parent), \
                mock.patch.object(br, "api_get", return_value=[raw("a", 5.3)]):
            br.load_vehicles(force=True)
        self.assertEqual(br.load_br_changes()["changes"][0]["new"], 5.3)


class MatchmakingTests(unittest.TestCase):
    def test_aircraft_raises_br(self):
        line = {"top_br": 13.3, "vehicles": [{"br": 14.3}, {"br": 13.3}]}
        self.assertEqual(br.br_label(line), "13.3 (MM 14.3)")
        self.assertEqual(br.br_label({"top_br": 13.3, "vehicles": [{"br": 13.0}]}), "13.3")


if __name__ == "__main__":
    unittest.main()
