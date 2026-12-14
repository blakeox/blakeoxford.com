"""Discover Atlas unittest modules without importing browser or script checks."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parent
PACKAGES = ('.', 'comparison', 'countries', 'iberia')
modules = [
    '.'.join(path.relative_to(ROOT).with_suffix('').parts)
    for package in PACKAGES
    for path in sorted((ROOT / package).glob('test_*.py'))
    if not path.stem.endswith('_browser')
]
suite = unittest.defaultTestLoader.loadTestsFromNames(modules)
if not suite.countTestCases():
    raise SystemExit('No Atlas unit tests discovered.')
sys.exit(not unittest.TextTestRunner(verbosity=1).run(suite).wasSuccessful())
