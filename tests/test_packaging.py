"""The Makefile is the base of every distribution package (deb, rpm, Arch, Nix): test what it installs."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import br_lineups as br  # noqa: E402

APP_ID = "io.github.pixtolero.WtBrLineups"


def make(*args, **kw):
    return subprocess.run(["make", "-C", str(ROOT), *args], capture_output=True, text=True, **kw)


@unittest.skipUnless(shutil.which("make"), "make not installed")
class MakeInstallTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dest = Path(cls.tmp.name)
        r = make("install", f"DESTDIR={cls.dest}", "PREFIX=/usr")
        assert r.returncode == 0, r.stderr
        cls.usr = cls.dest / "usr"

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_version_comes_from_the_source(self):
        self.assertEqual(make("-s", "version").stdout.strip(), br.__version__)

    def test_fhs_layout(self):
        expected = [
            "bin/wt-br-lineups", "bin/wt-br-lineups-cli",
            "share/wt-br-lineups/br_lineups.py", "share/wt-br-lineups/br_lineups_gui.py",
            "share/wt-br-lineups/names_override.json",
            f"share/applications/{APP_ID}.desktop",
            f"share/metainfo/{APP_ID}.metainfo.xml",
            "share/licenses/wt-br-lineups/LICENSE",
            "share/icons/hicolor/scalable/actions/wt-tank-symbolic.svg",
        ] + [f"share/icons/hicolor/{s}x{s}/apps/{APP_ID}.png" for s in (48, 64, 128, 256, 512)]
        for rel in expected:
            self.assertTrue((self.usr / rel).is_file(), rel)
        self.assertFalse(list(self.usr.rglob("__pycache__")))

    def test_modes_and_nothing_outside_usr(self):
        self.assertEqual([p.name for p in self.dest.iterdir()], ["usr"])
        for name in ("wt-br-lineups", "wt-br-lineups-cli"):
            self.assertTrue(os.access(self.usr / "bin" / name, os.X_OK), name)
        self.assertFalse(os.access(self.usr / "share/wt-br-lineups/br_lineups.py", os.X_OK))

    def test_launchers(self):
        gui = (self.usr / "bin/wt-br-lineups").read_text()
        cli = (self.usr / "bin/wt-br-lineups-cli").read_text()
        self.assertTrue(gui.startswith("#!/bin/sh\n"))
        self.assertIn("WT_LINEUPS_PACKAGED=1; export WT_LINEUPS_PACKAGED", gui)
        self.assertIn('exec "python3" "/usr/share/wt-br-lineups/br_lineups_gui.py" "$@"', gui)
        self.assertIn('"/usr/share/wt-br-lineups/br_lineups.py" "$@"', cli)

    def test_metainfo_has_version_and_date(self):
        path = self.usr / f"share/metainfo/{APP_ID}.metainfo.xml"
        root = ET.parse(path).getroot()
        self.assertEqual(root.findtext("id"), APP_ID)
        release = root.find("releases/release")
        self.assertEqual(release.get("version"), br.__version__)
        self.assertRegex(release.get("date"), r"^\d{4}-\d{2}-\d{2}$")
        self.assertNotIn("@", path.read_text())
        desktop = (self.usr / f"share/applications/{APP_ID}.desktop").read_text()
        self.assertIn(f"Icon={APP_ID}", desktop)

    def test_installed_copy_runs_and_is_marked_packaged(self):
        app = self.usr / "share/wt-br-lineups"
        code = f"import sys; sys.path.insert(0, {str(app)!r}); import br_lineups as b; print(b.__version__, b.PACKAGED)"
        for env_value, expected in (("1", "True"), ("", "False")):
            env = {**os.environ, "WT_LINEUPS_PACKAGED": env_value}
            out = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, env=env)
            self.assertEqual(out.stdout.split(), [br.__version__, expected], out.stderr)

    def test_shipped_names_file_found_next_to_the_installed_script(self):
        app = self.usr / "share/wt-br-lineups"
        code = (f"import sys; sys.path.insert(0, {str(app)!r}); import br_lineups as b; "
                f"print(b.load_name_overrides()); print(b.prettify('usa_ram_1'))")
        env = {k: v for k, v in os.environ.items() if k != "WT_LINEUPS_NAMES"}
        env["HOME"] = self.tmp.name                      # no ~/.config override
        out = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, env=env)
        lines = out.stdout.split("\n")
        self.assertEqual(lines[0], str(app / "names_override.json"), out.stderr)
        self.assertEqual(lines[1], "Ram 1")

    def test_licensedir_empty_skips_license_and_custom_prefix(self):
        with tempfile.TemporaryDirectory() as d:
            r = make("install", f"DESTDIR={d}", "PREFIX=/opt/x", "LICENSEDIR=", "PYTHON=/nix/py/bin/python3")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertFalse(list(Path(d).rglob("LICENSE")))
            self.assertIn('exec "/nix/py/bin/python3" "/opt/x/share/wt-br-lineups/br_lineups_gui.py"',
                          (Path(d) / "opt/x/bin/wt-br-lineups").read_text())

    def test_uninstall_removes_every_file(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(make("install", f"DESTDIR={d}").returncode, 0)
            self.assertEqual(make("uninstall", f"DESTDIR={d}").returncode, 0)
            self.assertEqual([p for p in Path(d).rglob("*") if p.is_file()], [])


class SearchPathTests(unittest.TestCase):
    def test_names_search_order(self):
        cands = [str(p) for p in br._names_candidates(None)]
        self.assertIn("/etc/wt-br-lineups/names_override.json", cands)
        self.assertLess(cands.index("/etc/wt-br-lineups/names_override.json"),
                        cands.index(str(Path(br.__file__).resolve().with_name("names_override.json"))))
        self.assertTrue(cands[0].endswith(".config/wt_lineups/names_override.json") or "WT_LINEUPS_NAMES" in os.environ)


class PackagingFilesTests(unittest.TestCase):
    def test_all_package_definitions_exist(self):
        for rel in ("packaging/debian/control", "packaging/debian/rules", "packaging/debian/copyright",
                    "packaging/rpm/wt-br-lineups.spec", "packaging/arch/PKGBUILD",
                    "packaging/nix/package.nix", "flake.nix", ".github/workflows/packages.yml"):
            self.assertTrue((ROOT / rel).is_file(), rel)

    def test_debian_rules_use_tabs(self):
        rules = (ROOT / "packaging/debian/rules").read_text().splitlines()
        self.assertIn("\tdh $@", rules)

    def test_workflows_are_valid_yaml(self):
        try:
            import yaml
        except ImportError:
            self.skipTest("PyYAML not installed")
        for wf in (ROOT / ".github/workflows").glob("*.yml"):
            data = yaml.safe_load(wf.read_text())
            self.assertIn("jobs", data, wf.name)


if __name__ == "__main__":
    unittest.main()
