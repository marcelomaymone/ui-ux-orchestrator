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
    def test_list(self):
        rc, out = run("external_ref.py", "--list")
        self.assertEqual(rc, 0); self.assertIn("emilkowalski/skills", out); self.assertIn("tasks=15", out)
    def test_no_task(self):
        rc, out = run("external_ref.py", "--task", "inexistente")
        self.assertEqual(rc, 2); self.assertIn("NO_TASK", out)
if __name__ == "__main__": unittest.main()
