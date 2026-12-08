# Release status — v1.0.0-rc.1

This is a candidate, not a signed-off v1.0.0 release. MIT and the public-source distribution were approved by the maintainer. The previous v0.4 Windows acceptance and historical benchmark remain separate from candidate testing.

## Changes

- The public benchmark viewer reads local runner output rather than a private evidence ZIP, with explicit missing/incomplete-data errors.
- Public transport tests use synthetic fixtures; historical results remain unchanged and private. The five-activity test fixture is a deliberately constructed example; its result fixture is synthetic, not an execution receipt.
- Added release docs, source license, ignored data/output paths and CI with mandatory CP-SAT and vulnerability checks.
- No solver, validator, benchmark runner or PSPLIB parser changes.

## Outstanding gates

- Real Windows candidate test run with OR-Tools, browser acceptance, and dependency vulnerability scan.
- GitHub CI execution and review of mutable action tags / pin immutable SHAs before final release.
- Browser CSV formula-like ID rejection has not been manually demonstrated. The pre-existing guard is preserved.
- No comprehensive security audit. Local server only.
- Confirm copyright notice holder wording before final release; generic project contributor notice used instead of guessing a legal name.
- Prior v0.4 import reset screenshot receipt is pending visual verification; test is automated in the candidate browser script.

## Candidate checks executed locally

- Frozen v0.4 archive SHA-256 and 76 manifest entries verified. All six `optischedule` modules, benchmark runner and independent auditor are byte-identical.
- Python: 33 discovered, 32 passed, one CP-SAT test skipped (OR-Tools unavailable in this execution environment). Strict gate correctly returned 1.
- Node: 13/13 passed, including stale-result invalidation with DOM doubles (not a browser).
- HTTP: passed serial execution, missing dependency rejection, missing benchmark response, synthetic benchmark transport, negative input and origin/host tests.
- Local reader: all 960 full and 20 pilot historical rows matched the private archive exactly, using temporary directories; no benchmark rerun.
- YAML parsed locally; Python source parsed. CI, browser smoke and vulnerability scan have not run.
