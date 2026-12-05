"""Runnable check for build.py board-key validation (issue #1).

Run from the repo root:  python -m unittest discover tests
Stdlib only, no network.
"""
import json, pathlib, subprocess, sys, tempfile, unittest

BUILD = pathlib.Path(__file__).resolve().parent.parent / "assets" / "build.py"
# A 1x1 transparent PNG.
PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000001000000010806000000"
    "1f15c4890000000d49444154789c6360000002000154a24f5d0000000049454e44ae426082")


def build(boards, *extra):
    d = pathlib.Path(tempfile.mkdtemp())
    (d / "shot.png").write_bytes(PNG)
    m = {"title": "Test", "out": "out.html",
         "boards": [{"title": "T", "image": "shot.png", **b} for b in boards]}
    (d / "m.json").write_text(json.dumps(m))
    r = subprocess.run([sys.executable, str(BUILD), str(d / "m.json"), *extra],
                       capture_output=True, text=True)
    return r, d / "out.html"


class BoardKeys(unittest.TestCase):
    def test_normal_manifest_builds(self):
        r, out = build([{"key": "cart"}, {"key": "cart_desktop"}])
        self.assertEqual(r.returncode, 0, r.stderr)
        page = out.read_text(encoding="utf-8")
        self.assertIn('data-board="cart_desktop"', page)
        self.assertNotIn("__IMG_", page)

    def test_bad_key_rejected(self):
        r, out = build([{"key": 'cart" onmouseover="alert(1)'}])
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("must match", r.stderr)
        self.assertFalse(out.exists())

    def test_duplicate_key_rejected(self):
        r, out = build([{"key": "cart"}, {"key": "cart"}])
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("duplicate board key", r.stderr)
        self.assertFalse(out.exists())

    def test_state_without_file_is_usage_error(self):
        r, _ = build([{"key": "cart"}], "--state")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("--state needs a file", r.stderr)
        self.assertNotIn("Traceback", r.stderr)


if __name__ == "__main__":
    unittest.main()
