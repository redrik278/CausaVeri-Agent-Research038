"""Emit unittest output to stdout to avoid Windows PowerShell stderr-as-error confusion."""
import sys
import unittest
from pathlib import Path

if __name__ == '__main__':
    start=str(Path(__file__).resolve().parent)
    suite=unittest.defaultTestLoader.discover(start,pattern='test_*.py')
    result=unittest.TextTestRunner(stream=sys.stdout,verbosity=2).run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
