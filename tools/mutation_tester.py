"""
AST-Based Mutation Testing & Kill-Score Engine
===============================================
Generates targeted AST mutations across app/ (relational boundaries,
boolean logic, quota arithmetic, and HTTP error status codes) and executes
the pytest suite inside isolated temporary workspace copies to measure the
real bug-catching Mutation Kill Score without modifying the working tree.
"""

from __future__ import annotations

import ast
import concurrent.futures
import copy
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_TARGETS = [
    "app/validators.py",
    "app/services.py",
    "app/resources.py",
]
REPORTS_DIR = ROOT / "reports"

_CMP_MUTATIONS = {
    ast.Lt: (ast.LtE, "<", "<="),
    ast.LtE: (ast.Lt, "<=", "<"),
    ast.Gt: (ast.GtE, ">", ">="),
    ast.GtE: (ast.Gt, ">=", ">"),
    ast.Eq: (ast.NotEq, "==", "!="),
    ast.NotEq: (ast.Eq, "!=", "=="),
    ast.In: (ast.NotIn, "in", "not in"),
    ast.NotIn: (ast.In, "not in", "in"),
}

_BINOP_MUTATIONS = {
    ast.Add: (ast.Sub, "+", "-"),
    ast.Sub: (ast.Add, "-", "+"),
}

_BOOLOP_MUTATIONS = {
    ast.And: (ast.Or, "and", "or"),
    ast.Or: (ast.And, "or", "and"),
}

_HTTP_STATUS_FLIP = {
    400: 200,
    401: 200,
    403: 200,
    404: 200,
    409: 200,
    502: 200,
    201: 400,
}


@dataclass
class MutantSpec:
    """Metadata describing a single AST mutation candidate."""

    mutant_id: str
    file_path: str
    line: int
    category: str
    before: str
    after: str
    mutated_source: str


def _collect_mutants_for_file(rel_path: str, source: str) -> List[MutantSpec]:
    """Discover deterministic, non-trivial AST mutations in a Python file."""
    tree = ast.parse(source)
    candidates: List[MutantSpec] = []
    idx = 0

    for node in ast.walk(tree):
        # 1. Relational / membership operators (<, <=, >, >=, ==, !=, in, not in)
        if isinstance(node, ast.Compare):
            for op_pos, op in enumerate(node.ops):
                op_type = type(op)
                if op_type in _CMP_MUTATIONS:
                    new_op_cls, before_sym, after_sym = _CMP_MUTATIONS[op_type]
                    mutated_tree = copy.deepcopy(tree)
                    for m_node in ast.walk(mutated_tree):
                        if (
                            isinstance(m_node, ast.Compare)
                            and getattr(m_node, "lineno", None) == node.lineno
                            and getattr(m_node, "col_offset", None) == node.col_offset
                        ):
                            m_node.ops[op_pos] = new_op_cls()
                            break
                    idx += 1
                    candidates.append(
                        MutantSpec(
                            mutant_id=f"{Path(rel_path).stem}-M{idx:03d}",
                            file_path=rel_path,
                            line=node.lineno,
                            category="relational_boundary",
                            before=before_sym,
                            after=after_sym,
                            mutated_source=ast.unparse(mutated_tree),
                        )
                    )

        # 2. Quota/resource arithmetic (+ <-> -) on BinOp (avoid string formatting)
        elif isinstance(node, ast.BinOp) and type(node.op) in _BINOP_MUTATIONS:
            if isinstance(node.left, ast.Constant) and isinstance(node.left.value, str):
                continue
            if isinstance(node.right, ast.Constant) and isinstance(node.right.value, str):
                continue
            new_op_cls, before_sym, after_sym = _BINOP_MUTATIONS[type(node.op)]
            mutated_tree = copy.deepcopy(tree)
            for m_node in ast.walk(mutated_tree):
                if (
                    isinstance(m_node, ast.BinOp)
                    and getattr(m_node, "lineno", None) == node.lineno
                    and getattr(m_node, "col_offset", None) == node.col_offset
                ):
                    m_node.op = new_op_cls()
                    break
            idx += 1
            candidates.append(
                MutantSpec(
                    mutant_id=f"{Path(rel_path).stem}-M{idx:03d}",
                    file_path=rel_path,
                    line=node.lineno,
                    category="arithmetic_operator",
                    before=before_sym,
                    after=after_sym,
                    mutated_source=ast.unparse(mutated_tree),
                )
            )

        # 3. Boolean operators (and <-> or)
        elif isinstance(node, ast.BoolOp) and type(node.op) in _BOOLOP_MUTATIONS:
            new_op_cls, before_sym, after_sym = _BOOLOP_MUTATIONS[type(node.op)]
            mutated_tree = copy.deepcopy(tree)
            for m_node in ast.walk(mutated_tree):
                if (
                    isinstance(m_node, ast.BoolOp)
                    and getattr(m_node, "lineno", None) == node.lineno
                    and getattr(m_node, "col_offset", None) == node.col_offset
                ):
                    m_node.op = new_op_cls()
                    break
            idx += 1
            candidates.append(
                MutantSpec(
                    mutant_id=f"{Path(rel_path).stem}-M{idx:03d}",
                    file_path=rel_path,
                    line=node.lineno,
                    category="boolean_logic",
                    before=before_sym,
                    after=after_sym,
                    mutated_source=ast.unparse(mutated_tree),
                )
            )

        # 4. Return boolean constant flips (True <-> False)
        elif isinstance(node, ast.Return) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, bool):
            orig = node.value.value
            mutated_tree = copy.deepcopy(tree)
            for m_node in ast.walk(mutated_tree):
                if (
                    isinstance(m_node, ast.Return)
                    and getattr(m_node, "lineno", None) == node.lineno
                    and isinstance(m_node.value, ast.Constant)
                    and m_node.value.value is orig
                ):
                    m_node.value = ast.Constant(value=not orig)
                    break
            idx += 1
            candidates.append(
                MutantSpec(
                    mutant_id=f"{Path(rel_path).stem}-M{idx:03d}",
                    file_path=rel_path,
                    line=node.lineno,
                    category="return_boolean",
                    before=str(orig),
                    after=str(not orig),
                    mutated_source=ast.unparse(mutated_tree),
                )
            )

        # 5. HTTP error/status code constants in resources.py
        elif (
            rel_path.endswith("resources.py")
            and isinstance(node, ast.Constant)
            and isinstance(node.value, int)
            and node.value in _HTTP_STATUS_FLIP
        ):
            orig_code = node.value
            new_code = _HTTP_STATUS_FLIP[orig_code]
            mutated_tree = copy.deepcopy(tree)
            for m_node in ast.walk(mutated_tree):
                if (
                    isinstance(m_node, ast.Constant)
                    and getattr(m_node, "lineno", None) == node.lineno
                    and getattr(m_node, "col_offset", None) == node.col_offset
                    and m_node.value == orig_code
                ):
                    m_node.value = new_code
                    break
            idx += 1
            candidates.append(
                MutantSpec(
                    mutant_id=f"{Path(rel_path).stem}-M{idx:03d}",
                    file_path=rel_path,
                    line=node.lineno,
                    category="http_status_code",
                    before=str(orig_code),
                    after=str(new_code),
                    mutated_source=ast.unparse(mutated_tree),
                )
            )

    return candidates


def _select_stratified_mutants(all_mutants: List[MutantSpec], max_mutants: int | None) -> List[MutantSpec]:
    """Select an evenly distributed sample across files and categories when capped."""
    if not max_mutants or len(all_mutants) <= max_mutants:
        return all_mutants
    step = len(all_mutants) / max_mutants
    return [all_mutants[int(i * step)] for i in range(max_mutants)]


def _evaluate_mutant(spec: MutantSpec, python_exe: str, timeout_sec: int = 20) -> dict:
    """Run pytest against a single mutant inside an isolated temporary directory."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_root = Path(tmp)
        shutil.copytree(ROOT / "app", tmp_root / "app")
        shutil.copytree(ROOT / "tests", tmp_root / "tests")
        shutil.copy2(ROOT / "pytest.ini", tmp_root / "pytest.ini")

        target_file = tmp_root / spec.file_path
        target_file.write_text(spec.mutated_source, encoding="utf-8")

        env = os.environ.copy()
        env["PYTHONPATH"] = str(tmp_root)

        cmd = [
            python_exe,
            "-m",
            "pytest",
            "tests/test_modules.py",
            "tests/test_classes_methods.py",
            "tests/test_functions.py",
            "-x",
            "-q",
            "--no-header",
            "--tb=line",
        ]
        try:
            proc = subprocess.run(
                cmd,
                cwd=str(tmp_root),
                env=env,
                capture_output=True,
                text=True,
                timeout=timeout_sec,
            )
            if proc.returncode == 0:
                status = "SURVIVED"
                failing_test = None
            else:
                status = "KILLED"
                match = re.search(r"FAILED\s+([^\s]+)", proc.stdout)
                failing_test = match.group(1) if match else "test_suite_failed"
        except subprocess.TimeoutExpired:
            status = "TIMEOUT"
            failing_test = "execution_timeout"

    return {
        "mutant_id": spec.mutant_id,
        "file": spec.file_path,
        "line": spec.line,
        "category": spec.category,
        "before": spec.before,
        "after": spec.after,
        "status": status,
        "failing_test": failing_test,
    }


def run_mutation_suite(
    targets: List[str] | None = None,
    max_mutants: int | None = 36,
    workers: int = 4,
    output_path: Path | None = None,
) -> dict:
    """Execute AST mutation testing and return a structured kill-score report."""
    target_files = targets or DEFAULT_TARGETS
    python_exe = sys.executable

    all_mutants: List[MutantSpec] = []
    for rel_path in target_files:
        src = (ROOT / rel_path).read_text(encoding="utf-8")
        all_mutants.extend(_collect_mutants_for_file(rel_path, src))

    selected = _select_stratified_mutants(all_mutants, max_mutants)

    results: List[dict] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(_evaluate_mutant, spec, python_exe) for spec in selected]
        for fut in concurrent.futures.as_completed(futures):
            results.append(fut.result())

    results.sort(key=lambda r: r["mutant_id"])
    killed = sum(1 for r in results if r["status"] in ("KILLED", "TIMEOUT"))
    survived = sum(1 for r in results if r["status"] == "SURVIVED")
    total = len(results)
    kill_score = round((killed / total) * 100, 2) if total else 0.0

    by_file = {}
    for r in results:
        entry = by_file.setdefault(r["file"], {"total": 0, "killed": 0, "survived": 0})
        entry["total"] += 1
        if r["status"] == "SURVIVED":
            entry["survived"] += 1
        else:
            entry["killed"] += 1

    report = {
        "total_candidates_discovered": len(all_mutants),
        "total_mutants_executed": total,
        "killed": killed,
        "survived": survived,
        "kill_score_pct": kill_score,
        "by_file": by_file,
        "mutants": results,
    }

    out_file = output_path or (REPORTS_DIR / "mutation_report.json")
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    summary = run_mutation_suite(max_mutants=None, workers=4)
    print(
        f"Mutation Testing Complete: {summary['killed']}/{summary['total_mutants_executed']} "
        f"killed ({summary['kill_score_pct']}% kill score; {summary['total_candidates_discovered']} total candidates)"
    )
