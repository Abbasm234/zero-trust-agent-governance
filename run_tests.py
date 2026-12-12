"""Run every unit test and print one line per test.

    python3 run_tests.py

This does the same as: python3 -m unittest discover -s tests -v
but prints each test as module.Class.test_name so the lines stay short.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path


class ShortResult(unittest.TextTestResult):
    def getDescription(self, test: unittest.TestCase) -> str:
        return test.id()


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.discover(str(Path(__file__).resolve().parent / "tests"))
    runner = unittest.TextTestRunner(stream=sys.stdout, verbosity=2, resultclass=ShortResult)
    sys.exit(0 if runner.run(suite).wasSuccessful() else 1)
