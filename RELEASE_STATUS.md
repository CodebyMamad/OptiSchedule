# Release verification — v1.0.0

## Evidence recorded on 2026-12-08

The release candidate was accepted on Windows and the initial GitHub-hosted Windows verification job passed in 2m 26s (commit `c6f2b1b1ef74649880030a47bd74e1a3832d519d`, run #1). The final release commit must pass its own CI before tagging or public publication. This document does not assert that a subsequent CI run has already passed.

| Check | Recorded result |
|---|---|
| Required Python tests on Windows | 33/33 passed; no skips |
| Post-pip-upgrade regression | 33/33 passed in 1.698 s |
| JavaScript logic tests | 13/13 passed in local preparation; CI step passed |
| HTTP integration | Passed on Windows and initial CI |
| Manual Firefox acceptance | Solver comparison, custom project, missing benchmark handling passed |
| v0.4 import reset | Both project/result import procedures showed NOT RUN, empty charts, and correct subsequent solve; screenshots and operator procedure retained privately |
| CSV export guard | Manual Firefox test with activity ID `=1+1` displayed the expected blocking message; no comprehensive spreadsheet security assessment |
| Dependency audit | Initial scan reported six distinct pip advisories (12 entries); pip upgraded from 25.1.1 to 26.3; subsequent scan reported zero known vulnerabilities across ten installed packages |
| GitHub CI | Initial candidate job passed, including pinned runtime requirements audit (not an audit of the entire runner) |

The three GitHub Actions references in this release source are pinned to full commit SHAs resolved from their v6 tags. The first successful CI used mutable tags, so the pinned workflow requires a new successful run. The Windows runner image, Node major version and audit tool are not fully pinned. The CI workflow does not run a real browser. The Playwright browser script is supplied but was not executed in the recorded CI.

## Historical benchmark and preservation

The original PSPLIB J30 evaluation remains distinct from release testing: 480 instances, 960 full-run schedules independently checked, plus 20 pilot schedules. CP-SAT matched 479/480 reference values and reported OPTIMAL on 475/480 instances. The remaining feasible result of 68 versus reference 67 is retained. No benchmark rerun is claimed. The candidate reader matched all 980 historical rows during private compatibility testing. Solver, independent validator, benchmark runner and parser were preserved from v0.4 without changes.

During candidate preparation, 32 of 33 Python tests passed and one CP-SAT test was skipped because OR-Tools was absent in the preparation environment; the strict gate correctly failed. Subsequent real Windows runs passed all 33. Historical evidence, negative findings, and raw audit reports are retained privately. Public transport tests use synthetic fixtures, not historical run receipts.

## Scope and release constraints

- Local loopback application only; no comprehensive security audit or guarantee of security. A clean vulnerability scan is point-in-time evidence.
- No PSPLIB raw data, reference tables, or detailed historical schedules are redistributed; their redistribution permission was not established.
- Third-party license declarations are summarized in THIRD_PARTY.md; this is not an exhaustive legal review. Project-owned material uses MIT with the generic project contributor notice.
- Narrow browser windows can wrap the OPTIMAL label and require horizontal chart scrolling.
- The release update changes documentation, the visible version label, and action references; it does not alter scheduling algorithms or historical results.
