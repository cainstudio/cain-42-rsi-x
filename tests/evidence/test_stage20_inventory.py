"""evidence/validate_registry.py must fail on bad evidence. Needs git and full history."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
STAGE = "evidence/rsix/stage20"
INVENTORY = f"{STAGE}/evidence_inventory.json"
PUBLISHED = "304c6e0bbe0bea6692cedfe88f7a54e5c2112a97"


@pytest.fixture
def repo(tmp_path):
    copy = tmp_path / "repo"
    subprocess.run(["git", "clone", "-q", "--shared", str(ROOT), str(copy)], check=True)
    shutil.rmtree(copy / "evidence")
    shutil.copytree(ROOT / "evidence", copy / "evidence", ignore=shutil.ignore_patterns("__pycache__"))
    return copy


def validate(repo):
    r = subprocess.run([sys.executable, "-B", "evidence/validate_registry.py"], cwd=repo, capture_output=True, text=True)
    result = json.loads(r.stdout)
    assert (r.returncode == 0) == result["ok"]
    return " | ".join(result["errors"])


def edit(repo, change, path=INVENTORY):
    data = json.loads((repo / path).read_text())
    change(data)
    (repo / path).write_text(json.dumps(data))


def artifact(data, suffix):
    return next(a for a in data["artifacts"] if a["path"].endswith(suffix))


def test_published_evidence_passes(repo):
    assert validate(repo) == ""


def test_registry_published_at_304c6e0_is_now_refused(repo):
    old = subprocess.run(["git", "show", f"{PUBLISHED}:evidence/claim_registry.json"], cwd=repo, check=True, capture_output=True).stdout
    (repo / "evidence/claim_registry.json").write_bytes(old)
    errors = validate(repo)
    assert "7cc90e422f457809d90f412ef5923f671a800ec0" in errors
    assert "C-005.artifact.pin" in errors


@pytest.mark.parametrize("path", [f"{STAGE}/stage20.24-checkpoint/raw/live-d021ae5/results.json",
                                  f"{STAGE}/stage20.24-checkpoint/checkpoint.patch",
                                  f"{STAGE}/stage20.24-checkpoint/rsix-stage20-24-governance.bundle"])
def test_modified_or_missing_file(repo, path):
    raw = (repo / path).read_bytes()
    (repo / path).write_bytes(raw[:-2] + b"x\n")
    assert f"{path}.sha256" in validate(repo)
    (repo / path).unlink()
    assert f"{path}.sha256" in validate(repo)


def test_unlisted_file(repo):
    (repo / STAGE / "extra.md").write_text("not in the inventory\n")
    assert "covers_release_files" in validate(repo)


def test_dropped_published_artifact(repo):
    def drop(d):
        d["artifacts"].remove(artifact(d, "governance/authorization.py")); d["artifact_count"] -= 1
    edit(repo, drop)
    assert "covers_published_changes" in validate(repo)


@pytest.mark.parametrize("stage", ["20.31", "20.32"])
def test_dropped_stage_code(repo, stage):
    def drop(d):
        d["artifacts"].remove(next(a for a in d["artifacts"] if a["path"] == "run_rsix.py" and a["increment"] == stage)); d["artifact_count"] -= 1
    edit(repo, drop)
    assert f"covers_stage{stage.replace('.', '_')}_code" in validate(repo)


@pytest.mark.parametrize("name,change,expected", [
    ("digest", lambda a: a.update(sha256="0" * 64), ".pin"),
    ("commit that does not exist", lambda a: a.update(commit="a" * 40), "does not exist"),
    ("wrong real commit", lambda a: a.update(commit="4bdea264adc3bfad0a2e7b965a0b6d9e672cc1a1"), ".pin"),
    ("short commit", lambda a: a.update(commit="304c6e0"), "not a full commit id"),
    ("missing field", lambda a: a.pop("limitations"), ".fields"),
    ("unknown class", lambda a: a["classification"].append("PROVEN"), ".classification"),
    ("audit claim", lambda a: a["classification"].append("INDEPENDENTLY AUDITED"), "no_external_assurance_claimed"),
    ("CI claim without a run", lambda a: a["classification"].append("CI-CONFIRMED"), ".ci"),
])
def test_bad_metadata(repo, name, change, expected):
    edit(repo, lambda d: change(artifact(d, "governance/authorization.py")))
    assert expected in validate(repo)


def test_partial_claim_needs_a_limitation(repo):
    edit(repo, lambda d: artifact(d, "run_rsix.py").update(limitations=[]))
    assert "partial_has_limits" in validate(repo)


def test_ci_run_from_an_earlier_commit(repo):
    edit(repo, lambda d: artifact(d, "security_profile.py")["ci"].update(head_sha="4bdea264adc3bfad0a2e7b965a0b6d9e672cc1a1"))
    assert ".ci" in validate(repo)


def test_checkpoint_cannot_be_called_integrated(repo):
    edit(repo, lambda d: d["checkpoint"].update(integrated=True))
    assert "marked_not_integrated" in validate(repo)


def test_checkpoint_bundle_must_hold_the_named_commit(repo):
    edit(repo, lambda d: d["checkpoint"].update(commit="5d7e9adc275bb0cccd1b5d912dd43f073938322e"))
    assert "bundle_tip" in validate(repo)


def test_science_boundary_cannot_move(repo):
    edit(repo, lambda d: d["claim_boundaries"].update({"Scientific RSI": "ESTABLISHED"}))
    assert "stage20.boundaries" in validate(repo)


def test_malformed_inventory(repo):
    (repo / INVENTORY).write_text('{"schema": ')
    assert "stage20.readable" in validate(repo)
