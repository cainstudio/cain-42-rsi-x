cwd=<LOCAL_WORKSPACE>/second-scan-runtime/companion-sources/cain42-action-gate-core
TMPDIR=<LOCAL_WORKSPACE>/second-scan-runtime/companion-tests/cain42-action-gate-core PYTHONPATH=src PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -B -m pytest -q -p no:cacheprovider --junitxml=result.xml tests
