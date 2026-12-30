import subprocess, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
S = ROOT / "skills/ui-ux-orchestrator/scripts"
def run(script, *args, cwd=None):
    r = subprocess.run([sys.executable, str(S/script), *args], cwd=cwd, capture_output=True, text=True)
    return r.returncode, r.stdout
class TestBmadDetect(unittest.TestCase):
    def test_absent(self):
        with tempfile.TemporaryDirectory() as d:
            rc, out = run("bmad_detect.py", "--workspace", d)
            self.assertEqual(rc, 2); self.assertIn("BMAD_ABSENT", out); self.assertIn("mode=host", out)
    def test_outdated(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"_bmad"; p.mkdir(); (p/"config.toml").write_text('version = "6.0.0"\n')
            rc, out = run("bmad_detect.py", "--workspace", d)
            self.assertEqual(rc, 2); self.assertIn("BMAD_OUTDATED", out)
    def test_ok(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"_bmad"; p.mkdir(); (p/"config.toml").write_text('version = "7.0.0"\n')
            rc, out = run("bmad_detect.py", "--workspace", d)
            self.assertEqual(rc, 0); self.assertIn("BMAD_OK", out); self.assertIn("mode=bmad", out)
class TestExternalRef(unittest.TestCase):
    def test_toml_fallback_matches_registry(self):
        # Python 3.10 has no tomllib; the fallback parser must read the real
        # registry identically. Exercised directly so it is covered on 3.12 too.
        import importlib.util
        spec = importlib.util.spec_from_file_location("external_ref", S/"external_ref.py")
        mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        reg_path = ROOT/"skills/ui-ux-orchestrator/references/external-skills.toml"
        parsed = mod.parse_toml_fallback(reg_path.read_text(encoding="utf-8"))
        self.assertEqual(parsed["source"]["repository"], "emilkowalski/skills")
        self.assertEqual(len(parsed["tasks"]), 15)
        self.assertEqual(parsed["tasks"]["design-engineering"]["bytes"], 14242)
        self.assertTrue(all(len(t["sha256"]) == 64 for t in parsed["tasks"].values()))
        try:
            import tomllib
        except ModuleNotFoundError:
            self.assertEqual(mod.load_registry(reg_path), parsed)
        else:
            with open(reg_path, "rb") as f:
                self.assertEqual(parsed, tomllib.load(f))
    def test_toml_fallback_rejects_garbage(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("external_ref", S/"external_ref.py")
        mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        with self.assertRaises(ValueError):
            mod.parse_toml_fallback("[source]\nnot a key value line\n")
    def test_list(self):
        rc, out = run("external_ref.py", "--list")
        self.assertEqual(rc, 0); self.assertIn("emilkowalski/skills", out); self.assertIn("tasks=15", out)
    def test_no_task(self):
        rc, out = run("external_ref.py", "--task", "inexistente")
        self.assertEqual(rc, 2); self.assertIn("NO_TASK", out)
if __name__ == "__main__": unittest.main()
