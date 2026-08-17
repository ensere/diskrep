import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import diskrep


def write_file(path: Path, size: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"x" * size)


class HumanSizeTest(unittest.TestCase):
    def test_bytes(self):
        self.assertEqual(diskrep.human_size(512), "512 B")

    def test_mib(self):
        self.assertEqual(diskrep.human_size(2 * diskrep.MB), "2.0 MiB")

    def test_gib(self):
        self.assertEqual(diskrep.human_size(int(1.5 * 1024 ** 3)), "1.5 GiB")


class CollectTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_sums_nested_files(self):
        write_file(self.root / "alpha" / "one.bin", 300)
        write_file(self.root / "alpha" / "deep" / "two.bin", 200)
        write_file(self.root / "beta" / "three.bin", 100)
        rows = diskrep.collect(self.root)
        self.assertEqual([row["name"] for row in rows], ["alpha", "beta"])
        self.assertEqual(rows[0]["bytes"], 500)
        self.assertEqual(rows[0]["files"], 2)

    def test_min_bytes_filters(self):
        write_file(self.root / "small" / "a.bin", 10)
        write_file(self.root / "big" / "b.bin", 5000)
        rows = diskrep.collect(self.root, min_bytes=1024)
        self.assertEqual([row["name"] for row in rows], ["big"])

    def test_top_limits_rows(self):
        for index in range(4):
            write_file(self.root / f"d{index}" / "f.bin", (index + 1) * 100)
        rows = diskrep.collect(self.root, top=2)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["name"], "d3")

    def test_symlinks_are_skipped(self):
        write_file(self.root / "real" / "a.bin", 100)
        (self.root / "link").symlink_to(self.root / "real")
        rows = diskrep.collect(self.root)
        self.assertEqual([row["name"] for row in rows], ["real"])

    def test_missing_root_raises(self):
        with self.assertRaises(NotADirectoryError):
            diskrep.collect(self.root / "nope")

    def test_single_file_is_one_row(self):
        write_file(self.root / "loose.bin", 42)
        rows = diskrep.collect(self.root)
        self.assertEqual(rows[0]["files"], 1)
        self.assertEqual(rows[0]["bytes"], 42)


class FormatTest(unittest.TestCase):
    def test_empty_rows_message(self):
        self.assertEqual(diskrep.format_table([]), "no entries matched the threshold")

    def test_table_has_header_and_row(self):
        table = diskrep.format_table([{"name": "alpha", "bytes": 2048, "files": 3}])
        lines = table.splitlines()
        self.assertIn("entry", lines[0])
        self.assertIn("alpha", lines[2])
        self.assertIn("2.0 KiB", lines[2])


class JsonTest(unittest.TestCase):
    def test_payload_keeps_integer_bytes(self):
        payload = diskrep.to_json(
            Path("/tmp"), [{"name": "a", "bytes": 10, "files": 1}]
        )
        self.assertIn('"total_bytes": 10', payload)
        self.assertIn('"bytes": 10', payload)


if __name__ == "__main__":
    unittest.main()
