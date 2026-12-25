import json, os
import pytest

# Child processes too: leftover bytecode makes quick_verify.sh report extra files in the checkout.
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"


@pytest.fixture
def matrix(request):
    """Append what a scenario really did to the file named by RSIX_MATRIX_OUT, for the evidence matrix."""
    def note(identifier, scenario, expected, actual, limit=""):
        path = os.environ.get("RSIX_MATRIX_OUT")
        if path:
            with open(path, "a") as f:
                f.write(json.dumps({"id": identifier, "scenario": scenario, "expected": expected, "actual": actual,
                                    "test": request.node.nodeid, "remaining_limit": limit}) + "\n")
    return note
