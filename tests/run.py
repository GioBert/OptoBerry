"""Run the checkout tests from any working directory."""
from pathlib import Path
import sys
import unittest

if __name__ == "__main__":
    tests = Path(__file__).resolve().parent
    sys.path.insert(0, str(tests.parent / "src"))
    suite = unittest.defaultTestLoader.discover(str(tests))
    if not suite.countTestCases():
        raise SystemExit("No tests discovered")
    raise SystemExit(not unittest.TextTestRunner().run(suite).wasSuccessful())
