# Portfolio of Work
## AST-Guided Dead-Code Elimination, Mutation Verification, and Stateful Property-Based Testing Framework for Cloud Self-Service APIs (`service.cloud.gov.in`)

---

| Field | Detail |
|-------|--------|
| **Student Name** | Abdul Razzaq |
| **Student ID** | `326271` |
| **Programme** | B.Tech CSE - Cloud Computing |
| **Batch** | 2028 |
| **University** | Lovely Professional University |
| **Problem Statement** | NIC Cloud Technology PS-1 (`service.cloud.gov.in`) |
| **Date** | 2026-11-26 |

---

## 1. Title & Problem Statement Overview

**Title:** *AST-Guided Dead-Code Elimination, Mutation Verification, and Stateful Property-Based Testing Framework for Cloud Self-Service APIs (`service.cloud.gov.in`)*

While conventional submissions for NIC Cloud Technology Problem Statement-1 stop at static `pytest` cases and basic line coverage, this framework elevates the reference `service.cloud.gov.in` Flask + Flask-RESTX backend (`flask-restx` used as Python 3.10+ / Werkzeug >= 2.1 drop-in replacement for `flask-restplus`) into a **self-verifying Cloud QA & Dead-Code Elimination Engine** combining:

1. **Categorized Automated Test Suite (`253` tests):** Module-level (`33`), Class & Method-level (`129`), and Parametrized Function-level (`91`).
2. **AST-Based Mutation Verification (`tools/mutation_tester.py`):** Injects 70 targeted AST bugs into isolated workspace copies to prove tests catch real boundary/logic faults (`70/70` killed = **100.0% Mutation Kill Score**).
3. **AST + Coverage.py Static-Dynamic Dead-Code Analyzer (`tools/dead_code_eliminator.py`):** Fuses Python AST call-graph/reachability parsing with `coverage.json` execution telemetry to risk-score dead code and generate valid unified-diff elimination patches.
4. **Stateful Property-Based Cloud Fuzzing (`tests/test_property_fuzzing.py`):** Uses `Hypothesis` (`RuleBasedStateMachine`) to fuzz randomized VM, volume, firewall, and hypervisor-crash sequences, mathematically proving Cloud Quota Conservation invariants.
5. **Chaos Fault-Injection & OpenAPI Contract-Drift Gate (`tools/chaos_schema_gate.py`) + Visual QA Dashboard (`reports/qa_dashboard.html`).**

---

## 2. System & Autonomous QA Architecture Diagram

```mermaid
flowchart TD
    subgraph Tests["Pytest + Hypothesis Verification Suite (264 Passed)"]
        TM["test_modules.py (33)"]
        TC["test_classes_methods.py (129)"]
        TF["test_functions.py (91)"]
        TP["test_property_fuzzing.py (6)"]
        TN["test_novel_engines.py (5)"]
    end

    subgraph App["Flask-RESTX Cloud Portal Backend (100% Coverage)"]
        INIT["app/__init__.py + app/models.py"]
        RES["app/resources.py (11 Endpoints)"]
        SVC["app/services.py (Auth, Quota, Compute, Storage, Network)"]
        VAL["app/validators.py (5 Pure Functions)"]
    end

    subgraph Engines["4 Novel QA & Verification Engines (tools/)"]
        MUT["mutation_tester.py<br/>70/70 Mutants Killed (100%)"]
        DCE["dead_code_eliminator.py<br/>AST + Coverage Fusion"]
        CHA["chaos_schema_gate.py<br/>6/6 Chaos + Drift Gate"]
        DASH["build_dashboard.py<br/>reports/qa_dashboard.html"]
    end

    Tests --> App
    Engines --> App
    MUT --> DASH
    DCE --> DASH
    CHA --> DASH
```

---

## 3. Unit Test & Novel Engine Categorization Strategy

| Layer | File | Scope & Verification Mechanism | Count / Outcome |
|-------|------|-------------------------------|-----------------|
| **Module-Level** | `tests/test_modules.py` | `create_app()`, config loading, `/api/v1` namespace routing, OpenAPI `swagger.json`, global HTTP handlers (`400`, `401`, `403`, `404`, `409`, `502`), and `register_models()`. | **33 PASSED** |
| **Class & Method-Level** | `tests/test_classes_methods.py` | `AuthTokenService`, `QuotaManager`, `ComputeProvisioningService`, `VolumeStorageService`, `NetworkSecurityService`, and all RESTX `Resource` classes via `test_client()` + `mocker.patch` across `200/201/400/401/403/404/409/502`. | **129 PASSED** |
| **Function-Level** | `tests/test_functions.py` | `@pytest.mark.parametrize` coverage of all 5 pure validation/RBAC functions in `app/validators.py`. | **91 PASSED** |
| **Stateful Fuzzing** | `tests/test_property_fuzzing.py` | Hypothesis `RuleBasedStateMachine` multi-step cloud sequences with random 502 hypervisor crashes + 5 stateless property fuzz tests. | **6 PASSED** |
| **Engine Self-Tests** | `tests/test_novel_engines.py` | Automated verification of AST mutant discovery, dead-code AST pruning, live & mutated OpenAPI contract drift, and 6 chaos scenarios. | **5 PASSED** |

---

## 4. Exact Pytest Execution & Coverage Report Summary

**Command Executed:**
```bash
pytest -v --cov=app --cov-branch --cov-report=term-missing --cov-report=html --cov-report=json:reports/coverage.json
```

**Terminal Output:**
```text
============================= test session starts =============================
platform win32 -- Python 3.13.13, pytest-9.2.0, pluggy-1.7.0 -- C:\Users\Abdul\Desktop\P1\.venv\Scripts\python.exe
cachedir: .pytest_cache
hypothesis profile 'default'
rootdir: C:\Users\Abdul\Desktop\P1
configfile: pytest.ini
testpaths: tests
plugins: hypothesis-6.170.17, cov-7.1.0, mock-3.17.0
collecting ... collected 264 items
...
=============================== tests coverage ================================
______________ coverage: platform win32, python 3.13.13-final-0 _______________

Name                Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------------------
app\__init__.py        39      0      2      0   100%
app\models.py          15      0      0      0   100%
app\resources.py      147      0      6      0   100%
app\services.py       265      0     70      0   100%
app\validators.py      69      0     44      0   100%
---------------------------------------------------------------
TOTAL                 535      0    122      0   100%
Coverage HTML written to dir htmlcov
Coverage JSON written to file reports/coverage.json
============================= 264 passed in 5.53s =============================
```

---

## 5. Novel Engine Verification Results

### 5.1 AST Mutation Testing Score (`tools/mutation_tester.py`)
Running AST mutations against isolated temporary copies of `app/` initially exposed **5 real test assertion gaps** despite 100% branch coverage (`services-M001` missing single-field empty credential check, `services-M030` missing `resize_vm` upper RAM boundary `256`, `services-M038` missing department ID assertion on `list_volumes`, and `services-M027`/`M029` missing `resize_vm` lower boundaries `vcpus=1, ram_gb=1`). After hardening those assertions in `tests/test_classes_methods.py`:

| Module | Mutants Executed | Killed | Survived | Kill Score |
|--------|-----------------:|-------:|---------:|-----------:|
| `app/validators.py` | 21 | 21 | 0 | **100.0%** |
| `app/services.py` | 39 | 39 | 0 | **100.0%** |
| `app/resources.py` | 10 | 10 | 0 | **100.0%** |
| **TOTAL** | **70** | **70** | **0** | **100.0%** |

### 5.2 AST + Coverage.py Dead-Code Elimination (`tools/dead_code_eliminator.py`)
- **Initial Dead-Code Audit:** 3 injected dead-code blocks (`_legacy_billing_estimator`, `_strict_validate_with_fallback`, `_deprecated_route_prefix_builder`) yielded `87%` coverage (`497` stmts, `72` missed).
- **Automated AST + Coverage Fusion Verification:** Live scan across all 5 modules in `app/` reports **0 remaining dead-code findings**, while the built-in benchmark confirms automatic detection (`risk_score` 92–98, `HIGH` severity) and valid AST pruning (`17` lines → `5` lines) via unified diff. Full log: `docs/DEAD_CODE_AUDIT.md`.

### 5.3 Chaos Fault-Injection & OpenAPI Schema-Drift Gate (`tools/chaos_schema_gate.py`)
- **OpenAPI Contract-Drift Gate:** Verified all **11** REST endpoints and **12** RESTX models against `swagger.json` with **0 live drifts**, and caught **3/3** injected contract mutations in the negative probe.
- **Chaos Fault-Injection (`6/6 PASSED`):** Verified HTTP `502` mapping, zero orphaned VMs/volumes/rules, and exact vCPU/RAM/storage quota rollback across simulated KVM, Ceph SAN, iSCSI, OVN SDN, and NIC SSO timeouts.

### 5.4 Visual HTML QA Dashboard (`reports/qa_dashboard.html`)
Generated via `tools/build_dashboard.py` with live SVG gauges for statement coverage (`100%`), branch coverage (`100%`), mutation kill score (`100.0%`), chaos rollback pass rate (`100.0%`), and full itemized audit tables.

---

*Prepared by Abdul Razzaq (Student ID: 326271) — B.Tech CSE - Cloud Computing, Batch 2028, Lovely Professional University*
