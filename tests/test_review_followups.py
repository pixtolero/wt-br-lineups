import argparse
import json
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import br_lineups as br  # noqa: E402


def raw(ident, country="usa", vt="medium_tank", brv=5.0, **kw):
    d = {"identifier": ident, "country": country, "vehicle_type": vt, "vehicle_sub_types": [],
         "realistic_ground_br": brv, "is_premium": False}
    d.update(kw)
    return d


def veh(i, cls, br_=5.0):
    return {"id": i, "country": "usa", "class": cls, "br": br_, "br_air": None, "premium": False,
            "blacklisted": False}


def gen_args(**kw):
    d = dict(br_gap=1.0, country="usa", cas=False, heli=False, include_premium=True, br=None,
             range=None, min_vehicles=3, slots=list(br.MODES["ground"]["slots"]), mode="ground")
    d.update(kw)
    return argparse.Namespace(**d)


class NamesTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(lambda: (br.NAME_IDS.clear(), br.NAME_TOKENS.clear()))

    def write(self, data, name="names.json"):
        p = Path(self.tmp.name) / name
        p.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
        return p

    def test_short_words_are_uppercased_by_default(self):
        br.NAME_IDS.clear(); br.NAME_TOKENS.clear()
        self.assertEqual(br.prettify("usa_ram_1"), "RAM-1")
        self.assertEqual(br.prettify("ussr_bmp_1"), "BMP-1")

    def test_token_override_and_no_merge(self):
        br.load_name_overrides(self.write({"tokens": {"Ram": "Ram"}}))
        self.assertEqual(br.prettify("usa_ram_1"), "Ram 1")
        self.assertEqual(br.prettify("ussr_bmp_1"), "BMP-1")          # untouched words keep the default

    def test_id_override_and_ignored_keys(self):
        br.load_name_overrides(self.write({"_comment": "x", "ids": {"usa_m3_lee": "M3 Lee", "_x": "no"}}))
        self.assertEqual(br.prettify("usa_m3_lee"), "M3 Lee")
        self.assertNotIn("_x", br.NAME_IDS)

    def test_malformed_or_missing_file_is_an_error(self):
        for bad in ("{not json", json.dumps({"tokens": 3}), json.dumps([1, 2])):
            with self.assertRaises(br.NamesFileError):
                br.load_name_overrides(self.write(bad))
        with self.assertRaises(br.NamesFileError):
            br.load_name_overrides(Path(self.tmp.name) / "missing.json")

    def test_shipped_file_is_valid(self):
        p = Path(__file__).resolve().parent.parent / "names_override.json"
        br.load_name_overrides(p)
        self.assertEqual(br.prettify("usa_ram_1"), "Ram 1")


class JunkAndFusionTests(unittest.TestCase):
    def setUp(self):
        br.NAME_IDS.clear(); br.NAME_TOKENS.clear()

    def vehicles(self, *raws):
        return br.dedupe_systems([br.normalize(r) for r in raws])

    def test_fusion_keeps_original_id(self):
        vs = self.vehicles(raw("fr_ags_fcs", "france", "spaa"), raw("fr_ags_launcher", "france", "spaa"))
        rep = next(v for v in vs if not v["blacklisted"])
        self.assertEqual(rep["id"], "fr_ags_fcs")
        self.assertEqual(rep["display_id"], "fr_ags")
        self.assertEqual(rep["name"], "AGS")
        other = next(v for v in vs if v["blacklisted"])
        self.assertEqual(other["id"], "fr_ags_launcher")
        self.assertIn("fr_ags", other["junk_reason"])

    def test_part_of_existing_vehicle(self):
        vs = self.vehicles(raw("it_ariete", "italy"), raw("it_ariete_radar", "italy", "spaa"))
        junk = [v for v in vs if v["blacklisted"]]
        self.assertEqual([v["id"] for v in junk], ["it_ariete_radar"])
        self.assertIn("it_ariete", junk[0]["junk_reason"])

    def test_blacklist_reason(self):
        self.assertEqual(br.blacklist_reason("ger_leopard_tutorial"), "pattern _tutorial$")
        self.assertIsNone(br.blacklist_reason("ger_leopard_2a4"))
        self.assertTrue(br.is_blacklisted("sdi_x"))
        v = br.normalize(raw("us_m1_kit_3rank"))
        self.assertTrue(v["blacklisted"] and v["junk_reason"].startswith("pattern"))
        self.assertIsNone(br.normalize(raw("us_m1"))["junk_reason"])

    def test_junk_report_groups_by_reason(self):
        import contextlib, io
        vs = self.vehicles(raw("sdi_fake"), raw("us_m1"), raw("us_m1_kit_3rank"))
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            br.junk_report(vs)
        out = buf.getvalue()
        self.assertIn("pattern ^sdi_", out)
        self.assertIn("sdi_fake", out)
        self.assertNotIn("us_m1 ", out.replace("us_m1_kit_3rank", ""))   # kept vehicles are not listed
        self.assertIn("matches nothing", out)                              # obsolete-pattern hint
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            br.junk_report(vs, "kit_3rank")
        self.assertNotIn("sdi_fake", buf.getvalue())


class SlotTests(unittest.TestCase):
    def window(self):
        return [veh("m1", "MBT", 5.0), veh("m2", "MBT", 4.7), veh("m3", "MBT", 4.7), veh("l1", "Light", 4.7)]

    def test_empty_slots_stay_empty(self):
        entries = br.compose_lineup(self.window(), ["MBT", "MBT", "TD", "Light", "SPAA"])
        self.assertEqual([e["slot"] for e in entries], ["MBT", "MBT", "TD", "Light", "SPAA"])
        self.assertEqual([e["vehicle"]["id"] if e["vehicle"] else None for e in entries],
                         ["m1", "m2", None, "l1", None])

    def test_fallback_fills_with_unused_vehicles(self):
        entries = br.compose_lineup(self.window(), ["MBT", "MBT", "TD", "Light", "SPAA"],
                                    fallback=br.GROUND_CLASSES)
        self.assertEqual([e["vehicle"]["id"] if e["vehicle"] else None for e in entries],
                         ["m1", "m2", "l1", "m3", None])
        self.assertEqual([e["substituted"] for e in entries], [False, False, True, True, False])           # TD takes the best unused vehicle (l1), Light then m3;
                                                                   # pool exhausted: SPAA stays empty

    def lineups(self, **kw):
        vs = [veh(f"t{i}", "MBT", 5.0 - 0.1 * i) for i in range(4)]
        for v in vs:
            v["name"], v["premium"] = v["id"].upper(), False
        return br.generate_lineups(vs, gen_args(**kw))

    def test_default_fills_slots_with_other_vehicles(self):
        top = max(self.lineups(), key=lambda l: l["top_br"])
        self.assertEqual(len(top["vehicles"]), 4)                      # 4 vehicles available -> 4 rows, no "—"
        self.assertTrue(all(e["vehicle"] for e in top["entries"]))
        self.assertEqual(top["substituted"], ["TD", "Light"])
        self.assertEqual(top["missing"], ["SPAA"])                     # pool exhausted: nothing left to put there
        md = br.render_markdown(self.lineups())
        self.assertNotIn("\u2014 (no", md)

    def test_strict_slots_reports_missing_slots(self):
        top = max(self.lineups(strict_slots=True), key=lambda l: l["top_br"])
        self.assertEqual(top["missing"], ["TD", "Light", "SPAA"])
        self.assertEqual(len(top["vehicles"]), 2)
        self.assertEqual([e["slot"] for e in top["entries"][-3:]], ["TD", "Light", "SPAA"])
        self.assertEqual(top["substituted"], [])
        self.assertIn("\u2014 (no TD in this BR window)", br.render_markdown(self.lineups(strict_slots=True)))

    def test_pdf_renders_both_modes(self):
        with tempfile.TemporaryDirectory() as d:
            for strict in (False, True):
                path = Path(d) / f"x{int(strict)}.pdf"
                br.render_pdf(self.lineups(strict_slots=strict), str(path))
                data = path.read_bytes()
                self.assertTrue(data.startswith(b"%PDF-1.4"))
                self.assertEqual(b"empty slot" in data, strict)       # "—  empty slot" rows only with --strict-slots


class TextMetricsTests(unittest.TestCase):
    def test_exact_afm_widths(self):
        self.assertAlmostEqual(br.text_w("iiiiiiii", 8.5), 8 * 222 * 8.5 / 1000)
        self.assertAlmostEqual(br.text_w("WWWWWWWW", 8.5), 8 * 944 * 8.5 / 1000)
        self.assertAlmostEqual(br.text_w("Hello", 10, bold=True), (722 + 556 + 278 + 278 + 611) / 100)
        self.assertAlmostEqual(br.text_w("é", 10), br.text_w("e", 10))      # accent: same as base letter
        self.assertAlmostEqual(br.text_w("—", 10), 10.0)

    def test_truncate(self):
        self.assertEqual(br.truncate_to("Leopard 2A7V PLSS", 8.5, 1000), "Leopard 2A7V PLSS")
        t = br.truncate_to("Leopard 2A7V PLSS", 8.5, br.text_w("Leopard 2A7V", 8.5) + 1)
        self.assertEqual(t, "Leopard 2A7V")
        t = br.truncate_to("Supercalifragilistic", 8.5, 40)
        self.assertTrue(t.endswith("…") and br.text_w(t, 8.5) <= 40)


if __name__ == "__main__":
    unittest.main()
