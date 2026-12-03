# RepoMedic dispatch safety audit (3 December 2026)

## Original problem and root cause

The PR node accepted a model review and sandbox `success` flag without independently checking a nonempty passing test count. On a GitHub API error it fabricated a PR number and URL, then marked the run successful. The local sandbox used `tarfile.extractall` on repository snapshots and silently substituted demo files when extraction failed. Native shell execution was the default if Docker was not explicitly selected.

## Changes

- A deterministic dispatch precondition now requires exit code zero, at least one passing test, no failures, an approved review, and nonempty patch files before any GitHub side effect.
- GitHub branch, file, SHA and PR failures stop dispatch; no simulated PR URL or success status is emitted on API failure.
- Repository snapshots are checked for traversal, links, special files, duplicates, excessive entry counts and oversized content before extraction. Invalid snapshots stop execution rather than becoming a demo run.
- Native execution requires `REPOMEDIC_ALLOW_NATIVE_DEMO=1`; otherwise a Docker sandbox must be explicitly configured with `USE_DOCKER_SANDBOX=true`.

```mermaid
flowchart LR
  P[Candidate patch] --> T[Sandbox tests]
  T --> G[Deterministic dispatch gate]
  G -->|Valid| H[GitHub branch and file updates]
  H --> R[GitHub confirms PR]
  G -->|Invalid| X[Stop]
  H -->|API failure| X
```

## Reproduction and evidence

Run `PYTHONPATH=apps/api python3 -m pytest -q tests/unit/test_jtp_dispatch_safety.py`. Four targeted tests passed locally for dispatch rejection, tar traversal and links, archive size bounds, and explicit native-demo selection. `python3 -m compileall -q` passed on the changed Python modules. The complete API test suite was not run because this checkout lacks its backend dependencies and external services. No live GitHub dispatch was attempted.

## Limits

This is a dispatch and snapshot safety improvement, not a proof of “zero hallucination.” The local Docker path still needs a dedicated nonroot image, network controls, and a verified match between the tested patch bytes and the bytes pushed to GitHub. The demo-only native path intentionally remains available with explicit opt-in and must never be used for untrusted repositories. A held-out multi-repository repair benchmark has not been run here.

**Verified resume bullet:** “Hardened an autonomous repair agent’s PR dispatch gate and repository-snapshot extraction; added adversarial tests for empty test results, unsafe archives, and native execution opt-in.”
