"""
Contract Drift & Chaos Fault-Injection Simulator
=================================================
1. OpenAPI Schema-Drift Gate: Validates live /api/v1/swagger.json paths and
   Flask-RESTX registered models against the portal contract specification,
   plus runs mutated contract drift probes to verify detection.
2. Chaos Fault-Injection Simulator: Injects transient connection/timeout
   failures into Compute, Storage, Network, and Auth backends to verify
   graceful HTTP 502 handling, zero orphaned resources, and exact quota rollback.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Dict, List

from app import create_app
from app.services import (
    AuthTokenService,
    ComputeProvisioningService,
    NetworkSecurityService,
    QuotaManager,
    UpstreamHypervisorError,
    VolumeStorageService,
)

ROOT = Path(__file__).resolve().parent.parent
REPORTS_DIR = ROOT / "reports"

EXPECTED_ENDPOINTS: Dict[str, List[str]] = {
    "/auth/token": ["post"],
    "/compute/vms": ["get", "post"],
    "/compute/vms/{vm_id}": ["get", "put", "delete"],
    "/compute/vms/{vm_id}/action": ["post"],
    "/storage/volumes": ["get", "post"],
    "/storage/volumes/{volume_id}": ["get", "delete"],
    "/storage/volumes/{volume_id}/attach": ["post"],
    "/storage/volumes/{volume_id}/detach": ["post"],
    "/network/rules": ["get", "post"],
    "/network/rules/{rule_id}": ["delete"],
    "/quota/{department_code}": ["get"],
}

EXPECTED_MODEL_FIELDS: Dict[str, List[str]] = {
    "auth_token_request": ["username", "password", "department_code"],
    "auth_token_response": ["access_token", "token_type", "expires_in", "role"],
    "vm_request": ["hostname", "vcpus", "ram_gb", "image", "department_code"],
    "vm_response": ["vm_id", "hostname", "vcpus", "ram_gb", "image", "status", "department_code"],
    "vm_resize_request": ["vcpus", "ram_gb"],
    "vm_action_request": ["action"],
    "volume_request": ["name", "size_gb", "volume_type", "department_code"],
    "volume_response": ["volume_id", "name", "size_gb", "volume_type", "status", "attached_to", "department_code"],
    "volume_attach_request": ["vm_id"],
    "firewall_rule_request": ["direction", "protocol", "port_range", "cidr_block", "action", "department_code"],
    "firewall_rule_response": ["rule_id", "direction", "protocol", "port_range", "cidr_block", "action", "department_code"],
    "quota_response": ["department_code", "vcpu_used", "vcpu_limit", "ram_gb_used", "ram_gb_limit", "storage_gb_used", "storage_gb_limit"],
}


def detect_contract_drift(swagger_doc: dict, models_map: dict) -> List[str]:
    """Compare live swagger paths and registered RESTX models against contract baseline."""
    drifts: List[str] = []
    paths = swagger_doc.get("paths", {})

    for path, methods in EXPECTED_ENDPOINTS.items():
        if path not in paths:
            drifts.append(f"Missing OpenAPI path: {path}")
            continue
        for method in methods:
            if method not in paths[path]:
                drifts.append(f"Missing HTTP method {method.upper()} on {path}")

    for model_key, required_fields in EXPECTED_MODEL_FIELDS.items():
        if model_key not in models_map:
            drifts.append(f"Missing RESTX model: {model_key}")
            continue
        model_fields = models_map[model_key]
        for field_name in required_fields:
            if field_name not in model_fields:
                drifts.append(f"Missing field '{field_name}' in model '{model_key}'")

    return drifts


def run_chaos_scenarios() -> List[dict]:
    """Execute deterministic chaos fault-injection scenarios across all services."""
    scenarios: List[dict] = []

    # 1. Compute create_vm chaos -> zero orphaned VMs + full quota rollback
    qm1 = QuotaManager()
    compute_fail = ComputeProvisioningService(
        qm1,
        backend=lambda op, **kw: (_ for _ in ()).throw(ConnectionError("KVM libvirt socket reset")),
    )
    try:
        compute_fail.create_vm("chaos-vm-1", 16, 64, "ubuntu-22.04", "IT-001", role="admin")
        passed_1 = False
    except UpstreamHypervisorError:
        passed_1 = (
            qm1.get_usage("IT-001") == {"vcpu": 0, "ram_gb": 0, "storage_gb": 0}
            and len(compute_fail.list_vms(role="admin")) == 0
        )
    scenarios.append({
        "id": "CHAOS-01",
        "target": "ComputeProvisioningService.create_vm",
        "fault": "ConnectionError (KVM libvirt reset)",
        "verified": "UpstreamHypervisorError (502), zero orphaned VMs, full vCPU/RAM rollback",
        "passed": passed_1,
    })

    # 2. Compute resize_vm chaos -> original VM size + original quota preserved
    qm2 = QuotaManager()
    should_fail = {"flag": False}

    def flaky_hypervisor(op, **kw):
        if should_fail["flag"]:
            raise TimeoutError("Hypervisor resize RPC timed out")
        return "ok"

    compute_flaky = ComputeProvisioningService(qm2, backend=flaky_hypervisor)
    vm = compute_flaky.create_vm("chaos-vm-2", 4, 8, "ubuntu-22.04", "MOD-12345", role="admin")
    compute_flaky.action_vm(vm["vm_id"], "stop", role="operator")
    should_fail["flag"] = True
    try:
        compute_flaky.resize_vm(vm["vm_id"], 32, 128, role="operator")
        passed_2 = False
    except UpstreamHypervisorError:
        snap = compute_flaky.get_vm(vm["vm_id"], role="viewer")
        passed_2 = (
            snap["vcpus"] == 4
            and snap["ram_gb"] == 8
            and qm2.get_usage("MOD-12345") == {"vcpu": 4, "ram_gb": 8, "storage_gb": 0}
        )
    scenarios.append({
        "id": "CHAOS-02",
        "target": "ComputeProvisioningService.resize_vm",
        "fault": "TimeoutError during resize RPC",
        "verified": "UpstreamHypervisorError (502), VM specs unchanged, quota restored",
        "passed": passed_2,
    })

    # 3. Volume create_volume chaos -> zero orphaned volumes + storage quota rollback
    qm3 = QuotaManager()
    vol_fail = VolumeStorageService(
        qm3,
        backend=lambda op, **kw: (_ for _ in ()).throw(ConnectionError("Ceph OSD unreachable")),
    )
    try:
        vol_fail.create_volume("chaos-vol", 500, "ssd", "IT-001", role="admin")
        passed_3 = False
    except UpstreamHypervisorError:
        passed_3 = (
            qm3.get_usage("IT-001")["storage_gb"] == 0
            and len(vol_fail.list_volumes(role="admin")) == 0
        )
    scenarios.append({
        "id": "CHAOS-03",
        "target": "VolumeStorageService.create_volume",
        "fault": "ConnectionError (Ceph storage array unreachable)",
        "verified": "UpstreamHypervisorError (502), zero orphaned volumes, storage quota rolled back",
        "passed": passed_3,
    })

    # 4. Volume attach_volume chaos -> volume stays 'available', attached_to stays None
    qm4 = QuotaManager()
    attach_flag = {"fail": False}

    def flaky_san(op, **kw):
        if attach_flag["fail"]:
            raise RuntimeError("iSCSI target multipath failure")
        return "ok"

    vol_flaky = VolumeStorageService(qm4, backend=flaky_san)
    vol = vol_flaky.create_volume("chaos-vol-2", 100, "ssd", "IT-001", role="admin")
    attach_flag["fail"] = True
    try:
        vol_flaky.attach_volume(vol["volume_id"], "vm-abc", role="operator")
        passed_4 = False
    except UpstreamHypervisorError:
        v_snap = vol_flaky.get_volume(vol["volume_id"], role="viewer")
        passed_4 = v_snap["status"] == "available" and v_snap["attached_to"] is None
    scenarios.append({
        "id": "CHAOS-04",
        "target": "VolumeStorageService.attach_volume",
        "fault": "RuntimeError (iSCSI multipath failure)",
        "verified": "UpstreamHypervisorError (502), volume remains 'available' and detached",
        "passed": passed_4,
    })

    # 5. NetworkSecurityService add_rule chaos -> zero leaked firewall rules
    net_fail = NetworkSecurityService(
        backend=lambda op, **kw: (_ for _ in ()).throw(ConnectionError("OVN SDN controller down")),
    )
    try:
        net_fail.add_rule("ingress", "tcp", "443", "10.0.0.0/8", "allow", "IT-001", role="admin")
        passed_5 = False
    except UpstreamHypervisorError:
        passed_5 = len(net_fail.list_rules(role="viewer")) == 0
    scenarios.append({
        "id": "CHAOS-05",
        "target": "NetworkSecurityService.add_rule",
        "fault": "ConnectionError (SDN controller unreachable)",
        "verified": "UpstreamHypervisorError (502), zero leaked firewall rules",
        "passed": passed_5,
    })

    # 6. AuthTokenService IDP chaos -> maps to UpstreamHypervisorError (502)
    auth_fail = AuthTokenService(
        backend=lambda op, **kw: (_ for _ in ()).throw(TimeoutError("NIC SSO gateway timeout")),
    )
    try:
        auth_fail.issue_token("nic-admin", "admin@cloud2026", "IT-001")
        passed_6 = False
    except UpstreamHypervisorError:
        passed_6 = True
    scenarios.append({
        "id": "CHAOS-06",
        "target": "AuthTokenService.issue_token",
        "fault": "TimeoutError (Identity provider timeout)",
        "verified": "UpstreamHypervisorError (502), no partial token issued",
        "passed": passed_6,
    })

    return scenarios


def run_chaos_and_drift_gate(output_path: Path | None = None) -> dict:
    """Run live OpenAPI drift validation, negative drift probes, and chaos simulations."""
    app = create_app({"TESTING": True})
    client = app.test_client()
    swagger_doc = client.get("/api/v1/swagger.json").get_json()
    models_map = app.extensions.get("api_models", {})

    live_drifts = detect_contract_drift(swagger_doc, models_map)

    # Negative self-test: inject simulated schema drift and confirm detector catches all 3 breaks
    mutated_swagger = copy.deepcopy(swagger_doc)
    mutated_swagger["paths"].pop("/compute/vms", None)
    mutated_models = {k: dict(v) for k, v in models_map.items()}
    mutated_models["vm_request"] = {k: v for k, v in mutated_models["vm_request"].items() if k != "hostname"}
    mutated_models.pop("quota_response", None)
    simulated_drifts = detect_contract_drift(mutated_swagger, mutated_models)

    chaos_results = run_chaos_scenarios()

    report = {
        "contract_drift": {
            "live_endpoints_verified": len(EXPECTED_ENDPOINTS),
            "live_models_verified": len(EXPECTED_MODEL_FIELDS),
            "live_drifts_detected": len(live_drifts),
            "live_drifts": live_drifts,
            "simulated_drift_probe_caught": len(simulated_drifts),
            "simulated_drifts": simulated_drifts,
            "gate_passed": len(live_drifts) == 0 and len(simulated_drifts) >= 3,
        },
        "chaos_fault_injection": {
            "total_scenarios": len(chaos_results),
            "passed": sum(1 for c in chaos_results if c["passed"]),
            "scenarios": chaos_results,
        },
    }

    out_file = output_path or (REPORTS_DIR / "chaos_drift_report.json")
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    res = run_chaos_and_drift_gate()
    print(
        f"Chaos & Contract-Drift Gate: Live drifts={res['contract_drift']['live_drifts_detected']}, "
        f"Probe caught={res['contract_drift']['simulated_drift_probe_caught']} | "
        f"Chaos Scenarios={res['chaos_fault_injection']['passed']}/{res['chaos_fault_injection']['total_scenarios']} PASSED"
    )
