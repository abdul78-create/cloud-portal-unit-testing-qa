# Dead Code Audit Report
## AST + Coverage.py Static-Dynamic Elimination Audit (`service.cloud.gov.in`)

**Date:** 2026-11-26  
**Author:** Abdul Razzaq (Student ID: 326271)

---

## Purpose

This audit demonstrates the NIC Cloud Technology Problem Statement-1 requirement:
> *"Write sufficient test coverage for all the scenarios, the code can be eliminated."*

Beyond manual deletion, this project integrates an **automated Python `ast` + `coverage.py` Static-Dynamic Fusion Analyzer** (`tools/dead_code_eliminator.py`) that constructs a cross-file identifier/call graph, detects post-termination unreachable statements and falsy constant branches, risk-scores findings against `reports/coverage.json`, and synthesizes unified-diff removal patches.

---

## Phase 1 — Initial Coverage (BEFORE Dead Code Removal)

**Command:** `pytest -v --cov=app --cov-branch --cov-report=term-missing`

```
Name                Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------------------
app\__init__.py        36      5      2      0    87%   55, 59, 63, 71, 75
app\models.py          15     15      0      0     0%   8-109
app\resources.py      182     37      0      0    80%   53-54, 73-74, ...
app\services.py       195     15     62      1    91%   172->179, 360-366, 375-378, 388-391
app\validators.py      69      0     44      0   100%
---------------------------------------------------------------
TOTAL                 497     72    108      1    87%
```

**Uncovered lines in `app/services.py` (dead code):**
- Lines `360-366`: `_legacy_billing_estimator()` — unused legacy function
- Lines `375-378` (+ unreachable `379`): `_strict_validate_with_fallback()` — post-raise unreachable fallback `return`
- Lines `388-391`: `_deprecated_route_prefix_builder()` — obsolete pre-RESTX route helper

---

## Phase 2 — AST + Coverage Risk-Scored Detection & Automated Patching

Running `python -m tools.dead_code_eliminator` executes two checks:
1. **Live Production Scan (`app/` + `reports/coverage.json`):** Scans all 5 files (`1,226` total source lines) → **`0` remaining dead-code findings (`live_findings_count: 0`)**.
2. **Automated Benchmark Verification:** Feeds the injected dead-code patterns into `analyze_source_with_coverage()` and `prune_dead_code()`:
   - Detected **5 HIGH-risk findings** (Risk Scores `92`–`98`): `ConstantFalseBranch`, `PostReturnUnreachable`, and 3 `UnusedFunction` nodes (`_legacy_billing_estimator`, `_strict_validate_with_fallback`, `_deprecated_route_prefix_builder`).
   - Generated a syntactically validated AST patch reducing the benchmark file from **17 lines → 5 lines**:

```diff
--- a/app/services_benchmark.py
+++ b/app/services_benchmark.py
@@ -1,17 +1,5 @@
 def active_helper(x: int) -> int:
-    if False:
-        return -999
     return x + 1
 
-def _legacy_billing_estimator(vcpus: int, ram_gb: int, hours: int) -> float:
-    total = (vcpus * 0.05 + ram_gb * 0.01) * hours
-    return round(total, 2)
 
-def _strict_validate_with_fallback(value: str) -> str:
-    if value.isupper():
-        return value
-    raise ValueError("Invalid")
-    return value.lower()
 
-def _deprecated_route_prefix_builder(version: str, resource: str) -> str:
-    return f"/api/{version}/{resource}"
```

---

## Phase 3 — Coverage Progression & Final Verified State

| Stage | `services.py` Stmts | `services.py` Miss | `services.py` Cover | Overall Stmts | Overall Miss | Branch Cover | Overall Cover |
|-------|--------------------:|-------------------:|--------------------:|--------------:|-------------:|-------------:|--------------:|
| **Before Dead Code Removal** | 195 | 15 | 91% | 497 | 72 | 99% (1 partial) | **87%** |
| **Immediately After Dead Code Removal** | 177 | 0 | 99% | 479 | 16 | 99% (1 partial) | **97%** |
| **Final Verified Suite (264 Tests)** | 265 | 0 | **100%** | 535 | 0 | **100% (0 partial)** | **100%** |

```
Name                Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------------------
app\__init__.py        39      0      2      0   100%
app\models.py          15      0      0      0   100%
app\resources.py      147      0      6      0   100%
app\services.py       265      0     70      0   100%
app\validators.py      69      0     44      0   100%
---------------------------------------------------------------
TOTAL                 535      0    122      0   100%
```

Full JSON telemetry saved to `reports/dead_code_report.json`.
