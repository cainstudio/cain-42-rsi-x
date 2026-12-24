cwd=<LOCAL_WORKSPACE>/second-scan-runtime/companion-sources/cain42-mcpgate-core
TMPDIR=<LOCAL_WORKSPACE>/second-scan-runtime/companion-tests/cain42-mcpgate-core PYTHONPATH=src PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -B -m pytest -q -p no:cacheprovider --junitxml=result.xml tests
