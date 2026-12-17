import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import diskrep


class EmptyRootTest(unittest.TestCase):
    def test_empty_directory_reports_threshold_message(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = diskrep.main([tmp])
        self.assertEqual(code, 0)
        self.assertIn("no entries matched the threshold", out.getvalue())


if __name__ == "__main__":
    unittest.main()
