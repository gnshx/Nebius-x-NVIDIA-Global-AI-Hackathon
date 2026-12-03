import io
import tarfile

import pytest

from agents.dispatch_policy import require_verified_dispatch
from services.nebius.archive_safety import extract_repository_tarball
from services.nebius.execution_policy import choose_execution_mode


def valid_state():
    return {
        "test_result": {"success": True, "exit_code": 0, "tests_passed": 2, "tests_failed": None, "tests_total": 2},
        "patch_review": {"correct": True, "issue_resolved": True},
        "current_patch": {"files": [{"path": "src/example.py", "patch": "--- a/src/example.py\n+++ b/src/example.py\n+pass"}]},
    }


def test_dispatch_requires_nonempty_tests_review_and_patch():
    state = valid_state()
    require_verified_dispatch(state)
    for changed in (
        {"test_result": dict(state["test_result"], tests_passed=0)},
        {"test_result": dict(state["test_result"], success=False)},
        {"test_result": dict(state["test_result"], tests_failed=1)},
        {"patch_review": dict(state["patch_review"], correct=False)},
        {"current_patch": {"files": []}},
    ):
        with pytest.raises(ValueError):
            require_verified_dispatch(dict(state, **changed))


def archive(member_name, *, member_type=tarfile.REGTYPE, payload=b"safe"):
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode="w") as tar:
        entry = tarfile.TarInfo(member_name)
        entry.type = member_type
        entry.size = len(payload) if member_type == tarfile.REGTYPE else 0
        if member_type == tarfile.SYMTYPE:
            entry.linkname = "../../outside"
        tar.addfile(entry, io.BytesIO(payload) if entry.size else None)
    return stream.getvalue()


def test_archive_rejects_traversal_and_links(tmp_path):
    extract_repository_tarball(archive("src/safe.py"), tmp_path)
    assert (tmp_path / "src/safe.py").read_bytes() == b"safe"
    for member, kind in (("../outside", tarfile.REGTYPE), ("/tmp/outside", tarfile.REGTYPE), ("safe-link", tarfile.SYMTYPE)):
        with pytest.raises(ValueError):
            extract_repository_tarball(archive(member, member_type=kind), tmp_path)
    assert not (tmp_path.parent / "outside").exists()


def test_archive_enforces_total_size(tmp_path):
    with pytest.raises(ValueError, match="size limit"):
        extract_repository_tarball(archive("big.py", payload=b"12345"), tmp_path, max_bytes=4)


def test_native_execution_requires_explicit_demo_opt_in():
    with pytest.raises(RuntimeError, match="Refusing native"):
        choose_execution_mode(True, {})
    with pytest.raises(RuntimeError, match="unavailable"):
        choose_execution_mode(False, {"USE_DOCKER_SANDBOX": "true"})
    assert choose_execution_mode(True, {"USE_DOCKER_SANDBOX": "true"}) == "docker"
    assert choose_execution_mode(False, {"REPOMEDIC_ALLOW_NATIVE_DEMO": "1"}) == "native_demo"
