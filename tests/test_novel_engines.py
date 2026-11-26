"""
Novel QA Engines Verification Suite
=====================================
Verifies the 4 novel engineering engines in tools/:
1. AST Mutation Generator (mutation candidate discovery)
2. AST + Coverage.py Dead-Code Analyzer & Safe Pruner
3. OpenAPI Contract-Drift Gate (live & mutated probes)
4. Chaos Fault-Injection Simulator
"""

import ast
import copy
from pathlib import Path

from app import create_app
from tools.chaos_schema_gate import (
    detect_contract_drift,
    run_chaos_scenarios,
)
from tools.dead_code_eliminator import (
    analyze_source_with_coverage,
    prune_dead_code,
    _collect_all_references,
)
from tools.mutation_tester import _collect_mutants_for_file

ROOT = Path(__file__).resolve().parent.parent


def test_mutation_generator_discovers_ast_mutants():
    """AST mutant collector generates valid syntactic mutations across app/."""
    validators_src = (ROOT / "app/validators.py").read_text(encoding="utf-8")
    mutants = _collect_mutants_for_file("app/validators.py", validators_src)
    assert len(mutants) >= 15
    for m in mutants:
        ast.parse(m.mutated_source)
        assert m.before != m.after


def test_dead_code_analyzer_catches_and_prunes_all_3_patterns():
    """AST + coverage fusion detects UnusedFunction, ConstantFalseBranch, and PostReturnUnreachable."""
    sample = (
        "def used_fn(x: int) -> int:\n"
        "    if False:\n"
        "        return -1\n"
        "    return x * 2\n\n"
        "def _unused_legacy(a: int) -> int:\n"
        "    return a + 1\n\n"
        "def _unreachable_tail(v: str) -> str:\n"
        "    raise ValueError('bad')\n"
        "    return v.lower()\n"
    )
    findings = analyze_source_with_coverage(
        sample,
        "app/sample.py",
        {"used_fn"},
        {2, 3, 6, 7, 11},
    )
    kinds = {f.kind for f in findings}
    assert "ConstantFalseBranch" in kinds
    assert "UnusedFunction" in kinds
    assert "PostReturnUnreachable" in kinds

    pruned, diff = prune_dead_code(sample, findings, "app/sample.py")
    assert "_unused_legacy" not in pruned
    assert "if False" not in pruned
    assert "v.lower()" not in pruned
    assert "def used_fn" in pruned
    assert "--- a/app/sample.py" in diff


def test_live_app_has_zero_high_risk_dead_code():
    """Live app/ modules contain zero unreferenced/unreachable HIGH-risk dead code."""
    app_files = sorted((ROOT / "app").glob("*.py"))
    test_files = sorted((ROOT / "tests").glob("*.py"))
    all_refs = _collect_all_references(app_files + test_files)
    high_findings = []
    for p in app_files:
        rel = p.relative_to(ROOT).as_posix()
        findings = analyze_source_with_coverage(p.read_text(encoding="utf-8"), rel, all_refs, set())
        high_findings.extend([f for f in findings if f.severity == "HIGH"])
    assert high_findings == []


def test_openapi_contract_drift_gate_live_and_mutated():
    """Live app passes contract drift gate; mutated schemas are caught."""
    app = create_app({"TESTING": True})
    client = app.test_client()
    swagger = client.get("/api/v1/swagger.json").get_json()
    models = app.extensions.get("api_models", {})

    assert detect_contract_drift(swagger, models) == []

    bad_swagger = copy.deepcopy(swagger)
    bad_swagger["paths"].pop("/compute/vms")
    bad_models = {k: dict(v) for k, v in models.items()}
    bad_models["vm_request"] = {}
    drifts = detect_contract_drift(bad_swagger, bad_models)
    assert any("/compute/vms" in d for d in drifts)
    assert any("hostname" in d for d in drifts)


def test_chaos_fault_injection_scenarios_all_pass():
    """All 6 chaos fault-injection rollback scenarios pass."""
    results = run_chaos_scenarios()
    assert len(results) == 6
    assert all(r["passed"] is True for r in results)
