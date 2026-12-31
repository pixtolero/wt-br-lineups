"""Tests the pure helpers of br_lineups_gui.py without GTK (extracted via ast)."""
import ast, unicodedata, unittest
from pathlib import Path

SRC = (Path(__file__).resolve().parent.parent / "br_lineups_gui.py").read_text(encoding="utf-8")
WANTED_FUNCS = {"flag_emoji", "origin_iso", "vehicle_tag", "fold"}
WANTED_VARS = {"TREE_ISO", "ISO_BY_NAME", "MAIN_NAMES", "SHORT_SUFFIX"}
ns = {"unicodedata": unicodedata}
tree = ast.parse(SRC)
body = [n for n in tree.body
        if (isinstance(n, ast.FunctionDef) and n.name in WANTED_FUNCS)
        or (isinstance(n, (ast.Assign, ast.AnnAssign)) and any(
            getattr(t, "id", None) in WANTED_VARS
            for t in (n.targets if isinstance(n, ast.Assign) else [n.target])))]
exec(compile(ast.Module(body=body, type_ignores=[]), "gui_helpers", "exec"), ns)


class FlagTests(unittest.TestCase):
    CASES = [
        ("a_7e_greece", "israel", "GR"), ("ah_64a_greece_usa", "israel", "GR"),
        ("ah_64d_netherlands", "usa", "NL"), ("amx_a_1a_brazil", "italy", "BR"),
        ("ca_27_mk32_malaysia", "britain", "MY"), ("ca_27_mk32_raaf", "britain", "AU"),
        ("hs-129b-2_romania_italy", "germany", "RO"), ("germ_kv_1B_finland", "ussr", "FI"),
        ("it_btr_80a_hungary", "italy", "HU"), ("us_m1_abrams", "usa", "US"),
        ("fr_cv_9035_nl", "france", "NL"), ("be_6", "ussr", "RU"),
        ("br_20_dr", "italy", "IT"), ("ro_43", "italy", "IT"),
    ]

    def test_origin(self):
        for uid, tree_name, want in self.CASES:
            with self.subTest(uid=uid):
                self.assertEqual(ns["origin_iso"]({"identifier": uid}, tree_name, {}), want)

    def test_flag_emoji(self):
        self.assertEqual(ns["flag_emoji"]("FR"), "\U0001F1EB\U0001F1F7")

    def test_search_fold(self):
        fold = ns["fold"]
        self.assertIn(fold("t34"), fold("T-34-85"))
        self.assertIn(fold("elephant"), fold("Éléphant"))
        self.assertEqual(fold(" - "), "")

    def test_tag(self):
        vt = ns["vehicle_tag"]
        self.assertEqual(vt({"event": True, "is_premium": True}), "event")
        self.assertEqual(vt({"is_premium": True}), "premium")
        self.assertIsNone(vt({}))


if __name__ == "__main__":
    unittest.main()
