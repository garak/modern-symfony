"""Tests for skills/modern-symfony/scripts/detect_symfony_version.py.

Run from the repo root: python3 -m unittest
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SCRIPTS = os.path.join(ROOT, "skills", "modern-symfony", "scripts")
sys.path.insert(0, SCRIPTS)
import detect_symfony_version as detect  # noqa: E402

# (constraint, floor, ceiling, open-ended), checked against Composer\Semver.
# Ceilings are capped at the newest minor the script knows.
CONSTRAINTS = [
    # Whitespace after the operator
    (">= 6.4", "6.4", "8.2", True), (">=  6.4", "6.4", "8.2", True), ("> 6.4", "6.4", "8.2", True),
    (">= 6.4 < 8.0", "6.4", "7.4", False), (">= 6.4, < 8.0", "6.4", "7.4", False),
    (">= 6.4 <= 7.4", "6.4", "7.4", False), (">= 5.4 < 6.0 || >= 6.4", "5.4", "8.2", True),
    # Ranges
    (">=6.4", "6.4", "8.2", True), (">=6.4 <8.0", "6.4", "7.4", False), (">=6.4,<8.0", "6.4", "7.4", False),
    (">=6.4 , <8.0", "6.4", "7.4", False), (">=6.4 <8", "6.4", "7.4", False), (">=6.4 <7.4", "6.4", "7.3", False),
    (">=6.4 <7.4.0", "6.4", "7.3", False), (">=6.4 <7.4.5", "6.4", "7.4", False), (">=6.4 <9.0", "6.4", "8.2", False),
    (">=6.4 !=7.0.0", "6.4", "8.2", True), ("6.4 - 7.4", "6.4", "7.4", False), ("6.4 - 7", "6.4", "7.4", False),
    # Caret, tilde, wildcard, exact
    ("^6.4", "6.4", "6.4", False), ("^7.2.5", "7.2", "7.4", False), ("~7.2", "7.2", "7.4", False),
    ("~7.2.0", "7.2", "7.2", False), ("7.4.*", "7.4", "7.4", False), ("7.*", "7.0", "7.4", False),
    ("7.x", "7.0", "7.4", False), ("7.4.3", "7.4", "7.4", False), ("v7.4.3", "7.4", "7.4", False),
    ("*", "0.0", "8.2", True),
    # Stability flags and aliases
    ("^7.4@beta", "7.4", "7.4", False), ("^8.0-dev", "8.0", "8.2", False), ("7.4.x-dev as 7.3.0", "7.4", "7.4", False),
    # OR branches
    ("^6.4|^7.4|^8.0", "6.4", "8.2", False), ("^6.4 || ^7.0", "6.4", "7.4", False),
    ("5.4.* || 6.4.*", "5.4", "6.4", False),
    # Newer than the script knows
    ("^9.0", "9.0", "8.2", True),
]


class ConstraintTest(unittest.TestCase):
    def test_bounds(self):
        for constraint, floor, ceiling, open_ended in CONSTRAINTS:
            with self.subTest(constraint=constraint):
                lo, hi = detect.parse_constraint(constraint)
                self.assertEqual((detect.fmt(lo), detect.fmt(hi or detect.LATEST), hi is None),
                                 (floor, ceiling, open_ended))

    def test_table_matches_the_newest_known_release(self):
        # The ceilings above are capped at 8.2. Check them again when KNOWN grows.
        self.assertEqual(detect.LATEST, (8, 2))

    def test_branch_nothing_can_satisfy_is_ignored(self):
        self.assertEqual(detect.parse_constraint(">=7.4 <7.2 || ^6.4"), ((6, 4), (6, 4)))

    def test_text_that_is_not_a_constraint(self):
        for text in (None, "", "dev-main", "@dev", "self.version"):
            with self.subTest(text=text):
                self.assertEqual(detect.parse_constraint(text), ((0, 0), None))


class OutputTest(unittest.TestCase):
    def run_script(self, composer):
        with tempfile.TemporaryDirectory() as root:
            with open(os.path.join(root, "composer.json"), "w", encoding="utf-8") as f:
                json.dump(composer, f)
            return subprocess.run([sys.executable, os.path.join(SCRIPTS, "detect_symfony_version.py"), root],
                                  capture_output=True, text=True, check=True).stdout

    def test_bundle_with_spaced_constraint(self):
        out = self.run_script({"type": "symfony-bundle", "require": {"php": ">= 8.1", "symfony/console": ">= 6.4 < 8.0"}})
        self.assertRegex(out, r"Floor [^:]*:\s+6\.4\b")
        self.assertRegex(out, r"Ceiling [^:]*:\s+7\.4\b")
        self.assertIn("--min 6.4 --max 7.4", out)


if __name__ == "__main__":
    unittest.main()
