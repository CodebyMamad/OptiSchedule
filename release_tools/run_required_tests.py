"""Run existing tests and reject skipped tests in release CI."""
import sys
import unittest
from pathlib import Path

# The driver lives outside the application package; resolve imports from the workspace.
sys.path.insert(0, str(Path.cwd()))

suite = unittest.defaultTestLoader.discover("tests")
result = unittest.TextTestRunner(verbosity=2).run(suite)
if result.skipped:
    print(f"Release gate: {len(result.skipped)} skipped test(s).", file=sys.stderr)
    sys.exit(1)
sys.exit(0 if result.wasSuccessful() else 1)
