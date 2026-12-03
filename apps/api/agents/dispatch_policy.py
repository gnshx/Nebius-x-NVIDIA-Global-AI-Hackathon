"""Deterministic precondition for any GitHub PR side effect."""


def require_verified_dispatch(state: dict) -> None:
    result = state.get("test_result") or {}
    review = state.get("patch_review") or {}
    patch = state.get("current_patch") or {}
    if not (
        result.get("success") is True
        and result.get("exit_code") == 0
        and isinstance(result.get("tests_passed"), int)
        and result["tests_passed"] > 0
        and result.get("tests_failed") in (None, 0)
        and isinstance(result.get("tests_total"), int)
        and result["tests_total"] >= result["tests_passed"]
    ):
        raise ValueError("PR dispatch refused: no passing nonempty test result")
    if review.get("correct") is not True or review.get("issue_resolved") is not True:
        raise ValueError("PR dispatch refused: patch review was not approved")
    if not patch.get("files"):
        raise ValueError("PR dispatch refused: patch has no files")
    if any(not file.get("path") or not str(file.get("patch", "")).strip() or file.get("operation") == "delete" for file in patch["files"]):
        raise ValueError("PR dispatch refused: incomplete patch file")
