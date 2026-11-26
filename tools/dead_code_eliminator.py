"""
AST + Coverage.py Static-Dynamic Dead-Code Analyzer & Safe Pruner
==================================================================
Fuses Python Abstract Syntax Tree (AST) structural/call-graph analysis with
dynamic execution telemetry from coverage.py JSON reports to detect unreachable
branches, post-termination statements, and unreferenced functions, assign
risk scores, and synthesize safe unified-diff removal patches.
"""

from __future__ import annotations

import ast
import difflib
import json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Set

ROOT = Path(__file__).resolve().parent.parent
REPORTS_DIR = ROOT / "reports"

_TERMINATING_NODES = (ast.Return, ast.Raise, ast.Break, ast.Continue)
_FRAMEWORK_ENTRYPOINT_NAMES = {"create_app", "register_models", "get", "post", "put", "delete"}


@dataclass
class DeadCodeFinding:
    """Structured dead-code finding produced by AST + coverage fusion."""

    file: str
    symbol: str
    kind: str
    start_line: int
    end_line: int
    static_reason: str
    dynamic_uncovered: bool
    risk_score: int
    severity: str


def _collect_all_references(paths: List[Path]) -> Set[str]:
    """Collect all identifier, attribute, and decorator references across paths."""
    refs: Set[str] = set()
    for path in paths:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
                refs.add(node.id)
            elif isinstance(node, ast.Attribute):
                refs.add(node.attr)
            elif isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    refs.add(node.func.id)
                elif isinstance(node.func, ast.Attribute):
                    refs.add(node.func.attr)
            elif isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    refs.add(alias.name)
    return refs


def _find_post_termination_statements(tree: ast.AST, rel_path: str, missing_lines: Set[int]) -> List[DeadCodeFinding]:
    """Detect statements occurring after return/raise/break/continue in a block."""
    findings: List[DeadCodeFinding] = []

    def _scan_body(body: List[ast.stmt], scope_name: str):
        terminated_at = None
        for stmt in body:
            if terminated_at is not None:
                start = stmt.lineno
                end = getattr(stmt, "end_lineno", start)
                uncovered = all(ln in missing_lines for ln in range(start, end + 1)) if missing_lines else True
                score = 95 if uncovered else 75
                findings.append(
                    DeadCodeFinding(
                        file=rel_path,
                        symbol=scope_name,
                        kind="PostReturnUnreachable",
                        start_line=start,
                        end_line=end,
                        static_reason=f"Statement unreachable after terminating statement at line {terminated_at}",
                        dynamic_uncovered=uncovered,
                        risk_score=score,
                        severity="HIGH" if score >= 80 else "MEDIUM",
                    )
                )
            elif isinstance(stmt, _TERMINATING_NODES):
                terminated_at = stmt.lineno

            for child_attr in ("body", "orelse", "finalbody"):
                child_body = getattr(stmt, child_attr, None)
                if isinstance(child_body, list):
                    _scan_body(child_body, getattr(stmt, "name", scope_name))

    for node in getattr(tree, "body", []):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            _scan_body(node.body, node.name)
        elif isinstance(node, ast.ClassDef):
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    _scan_body(item.body, f"{node.name}.{item.name}")

    return findings


def _find_constant_false_branches(tree: ast.AST, rel_path: str, missing_lines: Set[int]) -> List[DeadCodeFinding]:
    """Detect statically dead `if False:` / constant falsy branches."""
    findings: List[DeadCodeFinding] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.If) and isinstance(node.test, ast.Constant) and not node.test.value:
            start = node.lineno
            end = max(getattr(s, "end_lineno", s.lineno) for s in node.body) if node.body else start
            uncovered = all(ln in missing_lines for ln in range(start + 1, end + 1)) if missing_lines else True
            findings.append(
                DeadCodeFinding(
                    file=rel_path,
                    symbol=f"line_{start}",
                    kind="ConstantFalseBranch",
                    start_line=start,
                    end_line=end,
                    static_reason="Branch guarded by statically falsy constant condition",
                    dynamic_uncovered=uncovered,
                    risk_score=92,
                    severity="HIGH",
                )
            )
    return findings


def _find_unreferenced_functions(
    tree: ast.AST,
    rel_path: str,
    all_refs: Set[str],
    missing_lines: Set[int],
) -> List[DeadCodeFinding]:
    """Detect top-level functions with zero static references across app/ and tests/."""
    findings: List[DeadCodeFinding] = []
    for node in getattr(tree, "body", []):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if node.decorator_list or node.name in _FRAMEWORK_ENTRYPOINT_NAMES:
            continue
        if node.name not in all_refs:
            start = node.lineno
            end = getattr(node, "end_lineno", start)
            body_lines = [ln for ln in range(start + 1, end + 1)]
            uncovered = any(ln in missing_lines for ln in body_lines) if missing_lines else True
            score = 98 if uncovered else 70
            findings.append(
                DeadCodeFinding(
                    file=rel_path,
                    symbol=node.name,
                    kind="UnusedFunction",
                    start_line=start,
                    end_line=end,
                    static_reason=f"Top-level function '{node.name}' has zero static callers across codebase",
                    dynamic_uncovered=uncovered,
                    risk_score=score,
                    severity="HIGH" if score >= 80 else "MEDIUM",
                )
            )
    return findings


def analyze_source_with_coverage(
    source_code: str,
    rel_path: str,
    all_refs: Set[str],
    missing_lines: Set[int],
) -> List[DeadCodeFinding]:
    """Run static-dynamic dead-code fusion analysis on a single source string."""
    tree = ast.parse(source_code)
    findings: List[DeadCodeFinding] = []
    findings.extend(_find_post_termination_statements(tree, rel_path, missing_lines))
    findings.extend(_find_constant_false_branches(tree, rel_path, missing_lines))
    findings.extend(_find_unreferenced_functions(tree, rel_path, all_refs, missing_lines))
    findings.sort(key=lambda f: (f.start_line, f.end_line))
    return findings


def prune_dead_code(source_code: str, findings: List[DeadCodeFinding], rel_path: str) -> tuple[str, str]:
    """Safely prune HIGH-severity dead-code line ranges and return (new_source, unified_diff)."""
    remove_ranges = [
        (f.start_line, f.end_line)
        for f in findings
        if f.file == rel_path and f.severity == "HIGH"
    ]
    lines = source_code.splitlines(keepends=True)
    kept_lines = []
    for line_no, text in enumerate(lines, start=1):
        if any(start <= line_no <= end for start, end in remove_ranges):
            continue
        kept_lines.append(text)
    pruned = "".join(kept_lines)
    # Verify syntactic validity of pruned Python code
    ast.parse(pruned)

    diff = "".join(
        difflib.unified_diff(
            lines,
            pruned.splitlines(keepends=True),
            fromfile=f"a/{rel_path}",
            tofile=f"b/{rel_path}",
        )
    )
    return pruned, diff


def run_dead_code_analysis(coverage_json_path: Path | None = None, output_path: Path | None = None) -> dict:
    """Analyze the live app/ codebase and also verify detection on injected benchmark patterns."""
    app_files = sorted((ROOT / "app").glob("*.py"))
    test_files = sorted((ROOT / "tests").glob("*.py"))
    all_refs = _collect_all_references(app_files + test_files)

    cov_data: Dict[str, dict] = {}
    cov_path = coverage_json_path or (REPORTS_DIR / "coverage.json")
    if cov_path.exists():
        raw_cov = json.loads(cov_path.read_text(encoding="utf-8"))
        for fname, stats in raw_cov.get("files", {}).items():
            norm = fname.replace("\\", "/")
            cov_data[norm] = stats

    live_findings: List[DeadCodeFinding] = []
    scanned_files = []
    for path in app_files:
        rel_path = path.relative_to(ROOT).as_posix()
        src = path.read_text(encoding="utf-8")
        stats = cov_data.get(rel_path, {})
        missing = set(stats.get("missing_lines", []))
        file_findings = analyze_source_with_coverage(src, rel_path, all_refs, missing)
        live_findings.extend(file_findings)
        scanned_files.append(
            {
                "file": rel_path,
                "lines": len(src.splitlines()),
                "missing_lines_from_coverage": len(missing),
                "findings_count": len(file_findings),
            }
        )

    # Benchmark self-verification against the 3 injected problem-statement dead code patterns
    sample_dead_src = (
        'def active_helper(x: int) -> int:\n'
        '    if False:\n'
        '        return -999\n'
        '    return x + 1\n\n'
        'def _legacy_billing_estimator(vcpus: int, ram_gb: int, hours: int) -> float:\n'
        '    total = (vcpus * 0.05 + ram_gb * 0.01) * hours\n'
        '    return round(total, 2)\n\n'
        'def _strict_validate_with_fallback(value: str) -> str:\n'
        '    if value.isupper():\n'
        '        return value\n'
        '    raise ValueError("Invalid")\n'
        '    return value.lower()\n\n'
        'def _deprecated_route_prefix_builder(version: str, resource: str) -> str:\n'
        '    return f"/api/{version}/{resource}"\n'
    )
    sample_missing = {2, 3, 6, 7, 8, 14, 16, 17}
    bench_findings = analyze_source_with_coverage(
        sample_dead_src,
        "app/services_benchmark.py",
        {"active_helper"},
        sample_missing,
    )
    pruned_src, patch_diff = prune_dead_code(sample_dead_src, bench_findings, "app/services_benchmark.py")

    report = {
        "scanned_files": scanned_files,
        "live_findings_count": len(live_findings),
        "live_findings": [asdict(f) for f in live_findings],
        "benchmark_verification": {
            "injected_patterns_detected": len(bench_findings),
            "findings": [asdict(f) for f in bench_findings],
            "pruned_valid_ast": True,
            "lines_before": len(sample_dead_src.splitlines()),
            "lines_after": len(pruned_src.splitlines()),
            "unified_diff": patch_diff,
        },
    }

    out_file = output_path or (REPORTS_DIR / "dead_code_report.json")
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    res = run_dead_code_analysis()
    print(
        f"AST + Coverage Dead-Code Scan Complete: {res['live_findings_count']} live findings in app/ | "
        f"Benchmark detected & pruned {res['benchmark_verification']['injected_patterns_detected']} injected patterns."
    )
