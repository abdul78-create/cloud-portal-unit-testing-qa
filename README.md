<div align="center">

# Cloud Self-Service Portal (`service.cloud.gov.in`)
### AST-Guided Dead-Code Elimination, Mutation Verification & Stateful Property-Based QA Framework

[![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-RESTX%20(RESTPlus%20Compatible)-000000?logo=flask&logoColor=white)](https://flask-restx.readthedocs.io/)
[![Pytest](https://img.shields.io/badge/Tests-264%20Passed-2ea44f?logo=pytest&logoColor=white)](#verification-results)
[![Coverage](https://img.shields.io/badge/Line%20%26%20Branch%20Coverage-100%25-brightgreen)](#verification-results)
[![Mutation Score](https://img.shields.io/badge/Mutation%20Kill%20Score-100.0%25%20(70%2F70)-blueviolet)](#architecture--qa-pipeline)

**Author:** Abdul Razzaq (`ID: 326271`) · B.Tech CSE (Cloud Computing), Batch 2028 · Lovely Professional University

</div>

---

## Overview & Problem Statement Alignment

This project solves **NIC Cloud Challenge — Cloud Technology Problem Statement-1**: *Writing Unit Test Cases for the Cloud Self Service Portal (`service.cloud.gov.in`)* using **Python**, **Flask**, and **Flask-RESTPlus** (`flask-restx==1.3.2` is used as a Python 3.10+ / Werkzeug 3.x compatible drop-in replacement for `flask-restplus` while preserving identical REST API resource and Swagger schema patterns).

### How This Solution Solves Every Requirement

- **Automated Test Scripts Across All Architectural Layers:** Verifies REST endpoints, service orchestration, quota ceilings, RBAC permissions, and input validators with isolated mocks and Flask's `test_client()`—no live cloud credentials or network access required.
- **Explicit Categorization (Module, Class/Method, Function):** Separates tests into `tests/test_modules.py` (`33`), `tests/test_classes_methods.py` (`129`), and `tests/test_functions.py` (`91`), reinforced by stateful Hypothesis fuzzing (`tests/test_property_fuzzing.py`) and engine verification tests (`tests/test_novel_engines.py`).
- **Complete Test Descriptions & Outcomes:** Documents every test's purpose, preconditions/mocks, input data, and possible outcomes (`200`/`201` success, `400` validation error, `401`/`403` auth/RBAC denial, `409` quota conflict, `502` upstream hypervisor/SAN failure) in [`docs/TEST_CASE_DOCUMENTATION.md`](docs/TEST_CASE_DOCUMENTATION.md).
- **Coverage-Driven Dead-Code Elimination & 4 Novel QA Engines:** Combines `100%` line and branch coverage (`535` statements, `122` branches) with an **AST + `coverage.py` Dead-Code Pruner**, **AST Mutation Testing (`70/70` mutants killed)**, **Hypothesis Stateful Quota Fuzzing**, and a **Chaos & OpenAPI Contract-Drift Gate**.

---

## Architecture & QA Pipeline

```mermaid
flowchart LR
    subgraph Portal["Flask-RESTX Portal (app/)"]
        R["resources.py<br/>11 RESTX Endpoints & Error Mapper"]
        S["services.py<br/>Auth, Quota, VM, Volume, Firewall"]
        V["validators.py<br/>5 Pure Validation & RBAC Functions"]
        M["models.py & __init__.py<br/>12 Schemas, Factory & Global Handlers"]
    end

    subgraph Tests["Categorized Pytest + Hypothesis Suite (264 Tests)"]
        T1["test_modules.py (33)"]
        T2["test_classes_methods.py (129)"]
        T3["test_functions.py (91)"]
        T4["test_property_fuzzing.py (6) & test_novel_engines.py (5)"]
    end

    subgraph Engines["4 Novel QA & Elimination Engines (tools/)"]
        E1["mutation_tester.py<br/>AST Faults (70/70 Killed)"]
        E2["dead_code_eliminator.py<br/>AST + Coverage Pruner"]
        E3["chaos_schema_gate.py<br/>6/6 Chaos Rollbacks & Drift Gate"]
        E4["build_dashboard.py<br/>reports/qa_dashboard.html"]
    end

    R --> S --> V
    M --> R
    Tests --> Portal
    Engines --> Portal
    Engines --> Tests
```

---

## Visual Previews

| Visual HTML QA Dashboard (`reports/qa_dashboard.html`) | 100% Line & Branch Coverage (`htmlcov/index.html`) |
| :---: | :---: |
| ![QA Dashboard Overview](docs/images/qa-dashboard.png) | ![Pytest Coverage Report](docs/images/pytest-coverage.png) |

---

## Verification Results

| Metric / Gate | Result | Details |
| --- | --- | --- |
| **Pytest Suite** | **264 / 264 Passed** | Executed in ~5.5s across module, class/method, function, property fuzzing, and engine tests |
| **Statement Coverage** | **100%** | `535 / 535` statements covered (`0` missed) across `app/` |
| **Branch Coverage** | **100%** | `122 / 122` branches covered (`0` partial) across `app/` |
| **AST Mutation Kill Score** | **100.0% (70/70)** | `21/21` validators, `39/39` services, `10/10` resource mutants killed |
| **Dead-Code Elimination** | **Verified** | 3 legacy/unreachable blocks removed (`docs/DEAD_CODE_AUDIT.md`) + AST pruner benchmark (`reports/dead_code_report.json`) |
| **Chaos & Schema Gate** | **6 / 6 Passed** | Verified rollback on simulated `502` hypervisor/SAN faults and `0` live OpenAPI contract drifts |

---

## Project Structure

```text
P1/
├── app/
│   ├── __init__.py              # App factory, error handlers, /api/v1 & Swagger setup
│   ├── models.py                # 12 Flask-RESTX request/response models
│   ├── resources.py             # Auth, VM, Volume, Firewall, and Quota resources
│   ├── services.py              # QuotaManager, Compute, Volume, Network & Auth services
│   └── validators.py            # Hostname, CIDR, quota math, RBAC & project code helpers
├── tests/
│   ├── test_modules.py          # Module-level tests (33)
│   ├── test_classes_methods.py  # Class & method-level tests (129)
│   ├── test_functions.py        # Function-level parametrized tests (91)
│   ├── test_property_fuzzing.py # Hypothesis stateful & stateless property tests (6)
│   └── test_novel_engines.py    # Tests for mutation, AST dead-code & chaos/drift gates (5)
├── tools/
│   ├── mutation_tester.py       # Isolated AST mutation runner & kill-score analyzer
│   ├── dead_code_eliminator.py  # AST + coverage.json dead-code detector & safe pruner
│   ├── chaos_schema_gate.py     # Fault-injection rollback & OpenAPI schema drift checker
│   └── build_dashboard.py       # Generates offline visual report (reports/qa_dashboard.html)
├── docs/
│   ├── images/                  # Screenshots rendered in README.md
│   ├── pdf/                     # Exported submission PDFs
│   ├── PORTFOLIO_REPORT.md      # Academic portfolio report
│   ├── TEST_CASE_DOCUMENTATION.md # Detailed 264-case test matrix & possible outcomes
│   ├── STUDENT_UNDERTAKING.md   # Student declaration document
│   └── DEAD_CODE_AUDIT.md       # Dead-code audit & removal log
├── reports/                     # JSON reports, coverage.json & qa_dashboard.html
├── scripts/
│   └── export_pdfs.py           # Markdown-to-PDF export utility
├── pytest.ini
└── requirements.txt
```

---

## Quick Start & Commands

### 1. Environment Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Run Categorized Tests & Coverage

```powershell
# Run by category
python -m pytest -v tests/test_modules.py
python -m pytest -v tests/test_classes_methods.py
python -m pytest -v tests/test_functions.py
python -m pytest -v tests/test_property_fuzzing.py
python -m pytest -v tests/test_novel_engines.py

# Run full suite with line + branch coverage
python -m pytest -v --cov=app --cov-branch --cov-report=term-missing --cov-report=html --cov-report=json:reports/coverage.json
```

### 3. Run Novel QA Engines & Open Visual Dashboard

```powershell
python -m tools.mutation_tester
python -m tools.dead_code_eliminator
python -m tools.chaos_schema_gate
python -m tools.build_dashboard
start reports\qa_dashboard.html
```
