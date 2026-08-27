import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import diskrep


class ParseArgsTest(unittest.TestCase):
    def test_defaults(self):
        args = diskrep.parse_args([])
        self.assertEqual(args.root, ".")
        self.assertEqual(args.top, 15)
        self.assertEqual(args.min_mb, 0.0)
        self.assertFalse(args.json)

    def test_flags(self):
        args = diskrep.parse_args(["/var", "--top", "3", "--min-mb", "100", "--json"])
        self.assertEqual(args.top, 3)
        self.assertEqual(args.min_mb, 100.0)
        self.assertTrue(args.json)


class MainTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "logs").mkdir()
        (self.root / "logs" / "a.log").write_bytes(b"x" * 4096)

    def tearDown(self):
        self.tmp.cleanup()

    def run_main(self, argv):
        out = io.StringIO()
        err = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = diskrep.main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_table_output(self):
        code, out, _ = self.run_main([str(self.root)])
        self.assertEqual(code, 0)
        self.assertIn("logs", out)
        self.assertIn("4.0 KiB", out)

    def test_json_output(self):
        code, out, _ = self.run_main([str(self.root), "--json"])
        self.assertEqual(code, 0)
        self.assertIn('"entries"', out)

    def test_bad_top(self):
        code, _, err = self.run_main([str(self.root), "--top", "0"])
        self.assertEqual(code, 2)
        self.assertIn("--top", err)

    def test_negative_min_mb(self):
        code, _, err = self.run_main([str(self.root), "--min-mb", "-1"])
        self.assertEqual(code, 2)
        self.assertIn("--min-mb", err)

    def test_missing_root(self):
        code, _, err = self.run_main([str(self.root / "gone")])
        self.assertEqual(code, 1)
        self.assertIn("not a directory", err)


if __name__ == "__main__":
    unittest.main()
