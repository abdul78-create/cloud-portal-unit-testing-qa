"""
Stateful & Stateless Property-Based Cloud Fuzzing (Hypothesis)
==============================================================
Upgrade 3: Uses Hypothesis RuleBasedStateMachine and property strategies
to generate randomized multi-step cloud provisioning lifecycles (including
simulated upstream 502 hypervisor/SAN crashes) and verify mathematical
Cloud Quota & Resource Conservation invariants hold after every step.
"""

from __future__ import annotations

import pytest
from hypothesis import given, settings, strategies as st
from hypothesis.stateful import Bundle, RuleBasedStateMachine, invariant, rule

from app.services import (
    ComputeProvisioningService,
    NetworkSecurityService,
    QuotaExceededError,
    QuotaManager,
    UpstreamHypervisorError,
    VolumeStorageService,
)
from app.validators import (
    calculate_resource_quota_usage,
    normalize_project_code,
    validate_cidr_block,
    validate_vm_hostname,
)

DEPARTMENTS = ["IT-001", "MOD-12345", "FIN-999"]
VALID_HOSTNAMES = st.from_regex(r"[a-z][a-z0-9]{2,8}-[0-9]{2}", fullmatch=True)


# ═══════════════════════════════════════════════════════════════════════════
#  Stateful Cloud Lifecycle Invariant Fuzzer
# ═══════════════════════════════════════════════════════════════════════════

class CloudPortalStateMachine(RuleBasedStateMachine):
    """Generates random sequences of VM, Volume, and Firewall operations
    with optional simulated upstream 502 crashes, asserting quota invariants."""

    vms = Bundle("vms")
    volumes = Bundle("volumes")
    rules = Bundle("rules")

    def __init__(self):
        super().__init__()
        self._fault_mode = {"compute": False, "storage": False}

        def compute_backend(op, **kwargs):
            if self._fault_mode["compute"]:
                raise ConnectionError(f"Simulated hypervisor crash on {op}")

        def storage_backend(op, **kwargs):
            if self._fault_mode["storage"]:
                raise TimeoutError(f"Simulated SAN timeout on {op}")

        self.quota_mgr = QuotaManager()
        self.compute = ComputeProvisioningService(self.quota_mgr, backend=compute_backend)
        self.storage = VolumeStorageService(self.quota_mgr, backend=storage_backend)
        self.network = NetworkSecurityService()
        # Shadow oracle tracking expected active resource allocations
        self.active_vms = {}
        self.active_volumes = {}

    @rule(
        target=vms,
        dept=st.sampled_from(DEPARTMENTS),
        hostname=VALID_HOSTNAMES,
        vcpus=st.integers(min_value=1, max_value=64),
        ram_gb=st.integers(min_value=1, max_value=256),
        crash=st.booleans(),
    )
    def create_vm(self, dept, hostname, vcpus, ram_gb, crash):
        self._fault_mode["compute"] = crash
        try:
            vm = self.compute.create_vm(hostname, vcpus, ram_gb, "ubuntu-22.04", dept, role="admin")
        except (QuotaExceededError, UpstreamHypervisorError):
            self._fault_mode["compute"] = False
            return None
        finally:
            self._fault_mode["compute"] = False

        self.active_vms[vm["vm_id"]] = vm
        return vm["vm_id"]

    @rule(vm_id=vms, action=st.sampled_from(["stop", "start", "terminate"]), crash=st.booleans())
    def act_on_vm(self, vm_id, action, crash):
        if vm_id is None:
            return
        self._fault_mode["compute"] = crash
        try:
            vm = self.compute.action_vm(vm_id, action, role="operator")
            if vm["status"] == "terminated":
                self.active_vms.pop(vm_id, None)
        except (RuntimeError, UpstreamHypervisorError):
            pass
        finally:
            self._fault_mode["compute"] = False

    @rule(
        vm_id=vms,
        vcpus=st.integers(min_value=1, max_value=64),
        ram_gb=st.integers(min_value=1, max_value=256),
        crash=st.booleans(),
    )
    def resize_vm(self, vm_id, vcpus, ram_gb, crash):
        if vm_id is None:
            return
        self._fault_mode["compute"] = crash
        try:
            vm = self.compute.resize_vm(vm_id, vcpus, ram_gb, role="operator")
            self.active_vms[vm_id] = vm
        except (QuotaExceededError, RuntimeError, UpstreamHypervisorError):
            pass
        finally:
            self._fault_mode["compute"] = False

    @rule(
        target=volumes,
        dept=st.sampled_from(DEPARTMENTS),
        size_gb=st.integers(min_value=1, max_value=4096),
        vol_type=st.sampled_from(["ssd", "hdd"]),
        crash=st.booleans(),
    )
    def create_volume(self, dept, size_gb, vol_type, crash):
        self._fault_mode["storage"] = crash
        try:
            vol = self.storage.create_volume("fuzz-vol", size_gb, vol_type, dept, role="admin")
        except (QuotaExceededError, UpstreamHypervisorError):
            self._fault_mode["storage"] = False
            return None
        finally:
            self._fault_mode["storage"] = False

        self.active_volumes[vol["volume_id"]] = vol
        return vol["volume_id"]

    @rule(vol_id=volumes, vm_id=vms, crash=st.booleans())
    def attach_volume(self, vol_id, vm_id, crash):
        if vol_id is None or vm_id is None:
            return
        self._fault_mode["storage"] = crash
        try:
            self.storage.attach_volume(vol_id, vm_id, role="operator")
        except (RuntimeError, UpstreamHypervisorError):
            pass
        finally:
            self._fault_mode["storage"] = False

    @rule(vol_id=volumes, crash=st.booleans())
    def detach_volume(self, vol_id, crash):
        if vol_id is None:
            return
        self._fault_mode["storage"] = crash
        try:
            self.storage.detach_volume(vol_id, role="operator")
        except (RuntimeError, UpstreamHypervisorError):
            pass
        finally:
            self._fault_mode["storage"] = False

    @rule(vol_id=volumes, crash=st.booleans())
    def delete_volume(self, vol_id, crash):
        if vol_id is None or vol_id not in self.active_volumes:
            return
        dept = self.active_volumes[vol_id]["department_code"]
        self._fault_mode["storage"] = crash
        try:
            self.storage.delete_volume(vol_id, dept, role="admin")
            self.active_volumes.pop(vol_id, None)
        except (RuntimeError, UpstreamHypervisorError):
            pass
        finally:
            self._fault_mode["storage"] = False

    @rule(
        target=rules,
        dept=st.sampled_from(DEPARTMENTS),
        direction=st.sampled_from(["ingress", "egress"]),
        protocol=st.sampled_from(["tcp", "udp", "icmp"]),
        action=st.sampled_from(["allow", "deny"]),
    )
    def add_firewall_rule(self, dept, direction, protocol, action):
        rule_obj = self.network.add_rule(direction, protocol, "443", "10.0.0.0/8", action, dept, role="admin")
        return rule_obj["rule_id"]

    @rule(rule_id=rules)
    def remove_firewall_rule(self, rule_id):
        if rule_id is None:
            return
        try:
            self.network.remove_rule(rule_id, role="admin")
        except KeyError:
            pass

    @invariant()
    def quota_conservation_and_bounds_hold(self):
        """After every step, quota usage is bounded and matches active resources."""
        for dept in DEPARTMENTS:
            usage = self.quota_mgr.get_usage(dept)
            assert 0 <= usage["vcpu"] <= QuotaManager.DEFAULT_LIMITS["vcpu"]
            assert 0 <= usage["ram_gb"] <= QuotaManager.DEFAULT_LIMITS["ram_gb"]
            assert 0 <= usage["storage_gb"] <= QuotaManager.DEFAULT_LIMITS["storage_gb"]

            expected_vcpu = sum(
                v["vcpus"] for v in self.active_vms.values() if v["department_code"] == dept
            )
            expected_ram = sum(
                v["ram_gb"] for v in self.active_vms.values() if v["department_code"] == dept
            )
            expected_storage = sum(
                vol["size_gb"] for vol in self.active_volumes.values() if vol["department_code"] == dept
            )
            assert usage["vcpu"] == expected_vcpu
            assert usage["ram_gb"] == expected_ram
            assert usage["storage_gb"] == expected_storage

        for vol in self.storage.list_volumes(role="viewer"):
            if vol["status"] == "deleted":
                assert vol["attached_to"] is None


TestCloudPortalStatefulFuzzing = CloudPortalStateMachine.TestCase
TestCloudPortalStatefulFuzzing.settings = settings(max_examples=40, stateful_step_count=15, deadline=None)


# ═══════════════════════════════════════════════════════════════════════════
#  Stateless Property-Based Fuzzing on Validators
# ═══════════════════════════════════════════════════════════════════════════

@settings(max_examples=60, deadline=None)
@given(
    prefix=st.from_regex(r"[A-Za-z0-9]{1,20}", fullmatch=True),
    suffix=st.from_regex(r"[A-Za-z0-9]{1,20}", fullmatch=True),
)
def test_hostname_validation_idempotence(prefix, suffix):
    """Any normalized valid hostname remains unchanged when re-validated."""
    candidate = f"  {prefix}-{suffix}  "
    if len(candidate.strip()) < 3:
        candidate = f"vm-{prefix}-{suffix}"
    normalized = validate_vm_hostname(candidate)
    assert normalized == normalized.lower()
    assert validate_vm_hostname(normalized) == normalized


@settings(max_examples=80, deadline=None)
@given(
    o1=st.integers(min_value=0, max_value=255),
    o2=st.integers(min_value=0, max_value=255),
    o3=st.integers(min_value=0, max_value=255),
    o4=st.integers(min_value=0, max_value=255),
    prefix=st.integers(min_value=0, max_value=32),
)
def test_valid_cidr_always_passes_fuzz(o1, o2, o3, o4, prefix):
    """Every well-formed IPv4 CIDR block in [0..255]^4 / [0..32] passes."""
    cidr = f"{o1}.{o2}.{o3}.{o4}/{prefix}"
    assert validate_cidr_block(cidr) is True


@settings(max_examples=80, deadline=None)
@given(
    o1=st.integers(min_value=256, max_value=999),
    prefix=st.integers(min_value=0, max_value=32),
)
def test_out_of_range_cidr_octet_always_rejected(o1, prefix):
    """Any CIDR octet > 255 always raises ValueError."""
    with pytest.raises(ValueError, match="Invalid octet"):
        validate_cidr_block(f"{o1}.0.0.1/{prefix}")


@settings(max_examples=60, deadline=None)
@given(
    letters=st.from_regex(r"[a-zA-Z]{2,5}", fullmatch=True),
    digits=st.from_regex(r"[0-9]{3,8}", fullmatch=True),
)
def test_project_code_normalization_idempotent(letters, digits):
    """Valid project codes normalize to uppercase and are idempotent."""
    code = f" {letters}-{digits} "
    norm = normalize_project_code(code)
    assert norm == f"{letters.upper()}-{digits}"
    assert normalize_project_code(norm) == norm


@settings(max_examples=60, deadline=None)
@given(
    c_vcpu=st.integers(min_value=0, max_value=200),
    c_ram=st.integers(min_value=0, max_value=800),
    c_stor=st.integers(min_value=0, max_value=15000),
    r_vcpu=st.integers(min_value=0, max_value=64),
    r_ram=st.integers(min_value=0, max_value=256),
    r_stor=st.integers(min_value=0, max_value=5000),
)
def test_quota_usage_monotonicity_property(c_vcpu, c_ram, c_stor, r_vcpu, r_ram, r_stor):
    """Resulting usage equals exact sum and within_limits matches ceiling checks."""
    cur = {"vcpu": c_vcpu, "ram_gb": c_ram, "storage_gb": c_stor}
    req = {"vcpu": r_vcpu, "ram_gb": r_ram, "storage_gb": r_stor}
    res = calculate_resource_quota_usage(cur, req)
    assert res["vcpu"] == c_vcpu + r_vcpu
    assert res["ram_gb"] == c_ram + r_ram
    assert res["storage_gb"] == c_stor + r_stor
    expected_ok = (res["vcpu"] <= 128) and (res["ram_gb"] <= 512) and (res["storage_gb"] <= 10240)
    assert res["within_limits"] is expected_ok
