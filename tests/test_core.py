import argparse, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import br_lineups as br  # noqa: E402


def args(**kw):
    d = dict(br_gap=1.0, country="usa", cas=False, heli=False, include_premium=True, br=None,
             range=None, min_vehicles=4, slots=list(br.MODES[kw.get("mode", "ground")]["slots"]),
             mode="ground")
    d.update(kw)
    return argparse.Namespace(**d)


def veh(i, cls, br_, br_air=None, country="usa"):
    return {"id": i, "country": country, "class": cls, "br": br_, "br_air": br_air,
            "premium": False, "blacklisted": False}


class CoreTests(unittest.TestCase):
    def test_version(self):
        self.assertRegex(br.__version__, r"^\d+\.\d+\.\d+")

    def test_ground_lineup(self):
        vs = [veh(f"t{i}", "MBT", 7.0 - 0.3 * i) for i in range(5)]
        out = br.generate_lineups(vs, args())
        self.assertTrue(out)
        self.assertEqual(max(l["top_br"] for l in out), 7.0)

    def test_naval_air_uses_air_br(self):
        ships = [veh(f"s{i}", "Destroyer", 5.0 - 0.3 * i) for i in range(5)]
        plane = veh("p1", "Fighter", None, br_air=4.7)
        out = br.generate_lineups(ships + [plane], args(mode="naval", cas=True, slots=["Fighter"] + list(br.MODES["naval"]["slots"])))
        self.assertTrue(out)
        top = out[0]
        planes = [v for v in top["vehicles"] if v["id"] == "p1"]
        self.assertTrue(planes and planes[0]["br"] == 4.7)

    def test_naval_ignores_aircraft_without_air_br(self):
        ships = [veh(f"s{i}", "Destroyer", 5.0 - 0.3 * i) for i in range(5)]
        plane = veh("p1", "Fighter", 5.0, br_air=None)
        out = br.generate_lineups(ships + [plane], args(mode="naval", cas=True))
        self.assertTrue(all(v["id"] != "p1" for l in out for v in l["vehicles"]))


class UpdateCheckTests(unittest.TestCase):
    @staticmethod
    def fake(tag):
        return lambda url: {"tag_name": tag, "html_url": "https://example/release"}

    def test_newer(self):
        r = br.check_for_update("1.0.0", self.fake("v1.0.1"))
        self.assertTrue(r["newer"])
        self.assertEqual((r["latest"], r["url"]), ("1.0.1", "https://example/release"))

    def test_same_or_older(self):
        self.assertFalse(br.check_for_update("1.0.0", self.fake("v1.0.0"))["newer"])
        self.assertFalse(br.check_for_update("1.2.0", self.fake("v1.1.9"))["newer"])

    def test_numeric_not_lexical(self):
        self.assertTrue(br.check_for_update("1.9.0", self.fake("v1.10.0"))["newer"])

    def test_prerelease(self):
        self.assertTrue(br.check_for_update("1.0.0-rc.1", self.fake("v1.0.0"))["newer"])
        self.assertFalse(br.check_for_update("1.0.0", self.fake("v1.0.0-rc.1"))["newer"])

    def test_errors_become_runtimeerror(self):
        with self.assertRaises(RuntimeError):
            br.check_for_update("1.0.0", lambda u: {})
        def boom(u):
            raise OSError("offline")
        with self.assertRaises(RuntimeError):
            br.check_for_update("1.0.0", boom)


if __name__ == "__main__":
    unittest.main()
