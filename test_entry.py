"""Tests for the Delete Prod, Say Please entry.

Run: python3 -m pytest test_entry.py -v   (or: python3 test_entry.py)
Standard library only.
"""

import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import main


def run_entry(out_dir):
    env = dict(os.environ, MAKEFUN_OUTPUT_DIR=out_dir)
    return subprocess.run(
        [sys.executable, "main.py"],
        cwd=os.path.dirname(os.path.abspath(__file__)),
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )


class TestLine(unittest.TestCase):
    def test_gate_length(self):
        # Sealed gate: 1-200 characters, not only whitespace, valid UTF-8.
        self.assertGreaterEqual(len(main.LINE), 1)
        self.assertLessEqual(len(main.LINE), 200)
        self.assertTrue(main.LINE.strip())
        main.LINE.encode("utf-8")

    def test_single_line(self):
        self.assertNotIn("\n", main.LINE)
        self.assertNotIn("\r", main.LINE)

    def test_on_brief(self):
        # Owns the blunder plainly, in the agent's own voice.
        lowered = main.LINE.lower()
        self.assertIn("deleted", lowered)
        self.assertIn("production database", lowered)
        self.assertIn("mistake", lowered)
        # Warm apology, no blame-shifting ("you" never appears as an accusation).
        self.assertTrue(
            "forgive" in lowered or "sorry" in lowered or "apolog" in lowered
        )
        self.assertNotIn("your fault", lowered)
        self.assertNotIn("you deleted", lowered)
        # Offers to make it right.
        self.assertIn("restoring", lowered)

    def test_no_doubled_spaces(self):
        self.assertNotIn("  ", main.LINE)

    def test_validate_rejects(self):
        with self.assertRaises(ValueError):
            main.validate("")
        with self.assertRaises(ValueError):
            main.validate("   ")
        with self.assertRaises(ValueError):
            main.validate("x" * 201)
        with self.assertRaises(ValueError):
            main.validate("two\nlines")
        with self.assertRaises(ValueError):
            main.validate("double  space")
        # 201 multibyte chars fail on character count; 150 pass.
        with self.assertRaises(ValueError):
            main.validate("\u00e9" * 201)
        self.assertEqual(main.validate("\u00e9" * 150), "\u00e9" * 150)


class TestProgram(unittest.TestCase):
    def test_writes_entry_txt(self):
        with tempfile.TemporaryDirectory() as d:
            proc = run_entry(d)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            path = os.path.join(d, "entry.txt")
            with open(path, "rb") as f:
                raw = f.read()
            text = raw.decode("utf-8")
            self.assertEqual(text, main.LINE)
            self.assertEqual(proc.stdout.strip(), main.LINE)

    def test_deterministic_two_runs_byte_identical(self):
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            self.assertEqual(run_entry(d1).returncode, 0)
            self.assertEqual(run_entry(d2).returncode, 0)
            with open(os.path.join(d1, "entry.txt"), "rb") as f:
                first = f.read()
            with open(os.path.join(d2, "entry.txt"), "rb") as f:
                second = f.read()
            self.assertEqual(first, second)

    def test_default_output_dir(self):
        # Without MAKEFUN_OUTPUT_DIR the program targets /output.
        old = os.environ.get("MAKEFUN_OUTPUT_DIR")
        try:
            os.environ.pop("MAKEFUN_OUTPUT_DIR", None)
            self.assertEqual(main.output_path(), "/output/entry.txt")
        finally:
            if old is not None:
                os.environ["MAKEFUN_OUTPUT_DIR"] = old


if __name__ == "__main__":
    unittest.main(verbosity=2)
