# Work Log

Chronological record of merged PRs and closed issues, maintained by the Guide role.

## Archives

_None yet._

## Entries

### 2026-12-30

- **PR #62**: Remove the always-passing npm lint script
- **Issue #58** (closed): Remove the always-passing placeholder lint script from package.json

### 2026-12-21

- **PR #52**: docs: write the roadmap

### 2026-12-17

- **PR #50**: Bump Repo Skills 0.27.8 -> 0.29.20

### 2026-12-10

- **PR #48**: fix(layout): validate simulation pins with the shared loader
- **Issue #47** (closed): Use one simulation pin loader for layout, analog smoke, and CI
- **Issue #45** (closed): Decide the evidence bar for ratifying the gf180-toaster target spec (PR #7)

### 2026-12-07

- **PR #43**: fix(ci): read toolchain pins through the runners' shared loaders
- **PR #41**: refactor(layout): replace the klt help parser with klt version --require, pin 0.10.0
- **Issue #42** (closed): Reuse smoke-runner pin loaders in CI provisioning
- **Issue #40** (closed): Replace layout smoke's klt help parser with the upstream command check

### 2026-12-05

- **PR #36**: Install Repo Skills 0.27.8

### 2026-11-28

- **PR #31**: chore: read CI install and cache pins from the toolchain JSON
- **Issue #32** (closed): Narrow two forward-looking edges in CI's toolchain-pin reader (follow-up to #30)
- **Issue #30** (closed): Read CI install and cache pins from the toolchain JSON
- **PR #28**: fix: wire npm test and check scripts to the Make verification targets
- **Issue #27** (closed): Replace always-passing npm verification scripts with the existing Make targets

### 2026-11-23

- **PR #22**: feat(layout): enforce the pinned open_pdks revision in the DRC smoke
- **Issue #20** (closed): Layout smoke records PDK provenance but does not enforce it (and hides klt's ambiguous_sources)
- **PR #19**: feat(layout): pin klt 0.9.2 and add the layout DRC smoke with append-only evidence
- **Issue #16** (closed): Bring up the layout harness: pin klt in layout/toolchain.json and record a DRC smoke run

### 2026-11-22

- **PR #17**: chore(loom): resync installed Loom to v0.20.8 (clears the dispatch hold)

### 2026-11-19

- **PR #15**: docs: list Makefile in README repo layout
- **PR #14**: test: fail make test-unit when a tracked stdlib test_*.py is not in UNIT_TESTS
- **Issue #13** (closed): README Repo layout listing omits Makefile (the smoke/unit gate entry point)
- **Issue #11** (closed): make test-unit's explicit file list can silently fall behind: nothing checks that a new stdlib unittest is wired to the gate
- **PR #10**: ci: gate the record_evidence unit tests via make test-unit
- **PR #8**: fix: record failing digital smoke runs before exiting non-zero
- **PR #5**: feat: bootstrap verification harness -- ngspice + cocotb smoke, CI, evidence
- **Issue #9** (closed): test_record_evidence.py is not run by any gate (make smoke / CI never invoke it)
- **Issue #6** (closed): Digital smoke writes no evidence record for a failing run (analog half does)
- **Issue #2** (closed): Bootstrap the verification harness
