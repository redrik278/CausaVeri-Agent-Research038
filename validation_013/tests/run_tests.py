import unittest,sys
loader=unittest.TestLoader()
suite=loader.discover(start_dir=__file__.rsplit('\\',1)[0].rsplit('/',1)[0],pattern='test_*.py')
r=unittest.TextTestRunner(verbosity=2,stream=sys.stdout).run(suite)
sys.exit(0 if r.wasSuccessful() else 1)
