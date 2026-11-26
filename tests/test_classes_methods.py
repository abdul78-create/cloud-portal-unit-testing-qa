"""
Class & Method-Level Tests (Category 2)
=========================================
Tests for Flask-RESTX Resource classes (HTTP endpoints via test_client) and
backend service classes (QuotaManager, ComputeProvisioningService,
VolumeStorageService, NetworkSecurityService).

Problem Statement Category: Class & Method-Level Testing
"""

import pytest
from unittest.mock import MagicMock
from app import create_app
from app.services import (
    AuthTokenService,
    AuthenticationError,
    QuotaExceededError,
    UpstreamHypervisorError,
    QuotaManager,
    ComputeProvisioningService,
    VolumeStorageService,
    NetworkSecurityService,
)


# ── Fixtures ────────────────────────────────────────────────────────────

@pytest.fixture
def app():
    return create_app({"TESTING": True})


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def quota_mgr():
    return QuotaManager()


@pytest.fixture
def compute_svc(quota_mgr):
    return ComputeProvisioningService(quota_mgr)


@pytest.fixture
def volume_svc(quota_mgr):
    return VolumeStorageService(quota_mgr)


@pytest.fixture
def network_svc():
    return NetworkSecurityService()


# ═══════════════════════════════════════════════════════════════════════════
#  QuotaManager Tests
# ═══════════════════════════════════════════════════════════════════════════

class TestQuotaManager:
    """Test QuotaManager: get_usage, check_quota, reserve, release."""

    def test_get_usage_empty_department(self, quota_mgr):
        """New department has zero usage."""
        usage = quota_mgr.get_usage("IT-001")
        assert usage == {"vcpu": 0, "ram_gb": 0, "storage_gb": 0}

    def test_check_quota_within_limits(self, quota_mgr):
        """Quota check passes when within limits."""
        result = quota_mgr.check_quota("IT-001", {"vcpu": 4, "ram_gb": 8, "storage_gb": 100})
        assert result["within_limits"] is True
        assert result["vcpu"] == 4

    def test_check_quota_exceeds_limits(self, quota_mgr):
        """Quota check flags when limits exceeded."""
        result = quota_mgr.check_quota("IT-001", {"vcpu": 200, "ram_gb": 8, "storage_gb": 100})
        assert result["within_limits"] is False

    def test_reserve_success(self, quota_mgr):
        """Reserve resources under limit succeeds."""
        result = quota_mgr.reserve("IT-001", {"vcpu": 4, "ram_gb": 8, "storage_gb": 100})
        assert result["within_limits"] is True
        usage = quota_mgr.get_usage("IT-001")
        assert usage["vcpu"] == 4

    def test_reserve_exceeds_quota_raises(self, quota_mgr):
        """Reserve beyond limit raises PermissionError."""
        with pytest.raises(PermissionError, match="Quota exceeded"):
            quota_mgr.reserve("IT-001", {"vcpu": 200, "ram_gb": 8, "storage_gb": 100})

    def test_release_reduces_usage(self, quota_mgr):
        """Release reduces department usage."""
        quota_mgr.reserve("IT-001", {"vcpu": 10, "ram_gb": 20, "storage_gb": 500})
        result = quota_mgr.release("IT-001", {"vcpu": 4, "ram_gb": 8, "storage_gb": 100})
        assert result["vcpu"] == 6
        assert result["ram_gb"] == 12

    def test_release_does_not_go_negative(self, quota_mgr):
        """Releasing more than used floors at zero."""
        quota_mgr.reserve("IT-001", {"vcpu": 2, "ram_gb": 4, "storage_gb": 50})
        result = quota_mgr.release("IT-001", {"vcpu": 10, "ram_gb": 10, "storage_gb": 100})
        assert result["vcpu"] == 0
        assert result["ram_gb"] == 0

    def test_reserve_invalid_department_code(self, quota_mgr):
        """Invalid department code raises ValueError."""
        with pytest.raises(ValueError):
            quota_mgr.reserve("INVALID", {"vcpu": 1, "ram_gb": 1, "storage_gb": 1})

    def test_check_quota_invalid_department(self, quota_mgr):
        """Invalid dept code in check_quota raises ValueError."""
        with pytest.raises(ValueError):
            quota_mgr.check_quota("BAD!!!", {"vcpu": 1, "ram_gb": 1, "storage_gb": 1})

    def test_backend_injection(self):
        """QuotaManager accepts backend dependency."""
        mock_backend = MagicMock()
        qm = QuotaManager(backend=mock_backend)
        assert qm._backend is mock_backend


# ═══════════════════════════════════════════════════════════════════════════
#  ComputeProvisioningService Tests
# ═══════════════════════════════════════════════════════════════════════════

class TestComputeProvisioningService:
    """Test VM create, resize, action, get, list."""

    def test_create_vm_success(self, compute_svc):
        """Create a VM with valid params returns running VM."""
        vm = compute_svc.create_vm("web-server-01", 4, 8, "ubuntu-22.04", "IT-001", role="admin")
        assert vm["status"] == "running"
        assert vm["hostname"] == "web-server-01"
        assert vm["vcpus"] == 4

    def test_create_vm_invalid_hostname(self, compute_svc):
        """Create VM with bad hostname raises ValueError."""
        with pytest.raises(ValueError):
            compute_svc.create_vm("a", 4, 8, "ubuntu", "IT-001", role="admin")

    def test_create_vm_invalid_vcpus(self, compute_svc):
        """vCPUs out of range raises ValueError."""
        with pytest.raises(ValueError, match="vCPUs must be"):
            compute_svc.create_vm("good-host", 0, 8, "ubuntu", "IT-001", role="admin")

    def test_create_vm_invalid_ram(self, compute_svc):
        """RAM out of range raises ValueError."""
        with pytest.raises(ValueError, match="RAM must be"):
            compute_svc.create_vm("good-host", 4, 300, "ubuntu", "IT-001", role="admin")

    def test_create_vm_viewer_forbidden(self, compute_svc):
        """Viewer role cannot create VMs."""
        with pytest.raises(PermissionError):
            compute_svc.create_vm("good-host", 4, 8, "ubuntu", "IT-001", role="viewer")

    def test_create_vm_quota_exceeded(self, compute_svc):
        """Creating VM that exceeds quota raises PermissionError."""
        with pytest.raises(PermissionError, match="Quota exceeded"):
            compute_svc.create_vm("big-vm-host", 64, 256, "ubuntu", "IT-001", role="admin")
            compute_svc.create_vm("big-vm-two", 64, 256, "ubuntu", "IT-001", role="admin")
            compute_svc.create_vm("over-quota", 64, 256, "ubuntu", "IT-001", role="admin")

    def test_get_vm_success(self, compute_svc):
        """Get an existing VM by ID."""
        vm = compute_svc.create_vm("get-test-vm", 2, 4, "centos", "IT-001", role="admin")
        result = compute_svc.get_vm(vm["vm_id"], role="viewer")
        assert result["hostname"] == "get-test-vm"

    def test_get_vm_not_found(self, compute_svc):
        """Get non-existent VM raises KeyError."""
        with pytest.raises(KeyError, match="not found"):
            compute_svc.get_vm("vm-nonexistent", role="viewer")

    def test_resize_vm_success(self, compute_svc):
        """Resize a stopped VM."""
        vm = compute_svc.create_vm("resize-vm", 2, 4, "ubuntu", "IT-001", role="admin")
        compute_svc.action_vm(vm["vm_id"], "stop", role="operator")
        resized = compute_svc.resize_vm(vm["vm_id"], 4, 8, role="operator")
        assert resized["vcpus"] == 4
        assert resized["ram_gb"] == 8

    def test_resize_vm_must_be_stopped(self, compute_svc):
        """Resize a running VM raises RuntimeError."""
        vm = compute_svc.create_vm("running-vm", 2, 4, "ubuntu", "IT-001", role="admin")
        with pytest.raises(RuntimeError, match="stopped"):
            compute_svc.resize_vm(vm["vm_id"], 4, 8, role="operator")

    def test_resize_vm_invalid_vcpus(self, compute_svc):
        """Resize with invalid vCPUs raises ValueError."""
        vm = compute_svc.create_vm("resize-vm2", 2, 4, "ubuntu", "IT-001", role="admin")
        compute_svc.action_vm(vm["vm_id"], "stop", role="operator")
        with pytest.raises(ValueError, match="vCPUs"):
            compute_svc.resize_vm(vm["vm_id"], 100, 4, role="operator")

    def test_resize_vm_invalid_ram(self, compute_svc):
        """Resize with invalid RAM raises ValueError."""
        vm = compute_svc.create_vm("resize-vm3", 2, 4, "ubuntu", "IT-001", role="admin")
        compute_svc.action_vm(vm["vm_id"], "stop", role="operator")
        with pytest.raises(ValueError, match="RAM"):
            compute_svc.resize_vm(vm["vm_id"], 4, 999, role="operator")

    def test_action_vm_stop(self, compute_svc):
        """Stop a running VM."""
        vm = compute_svc.create_vm("stop-vm", 2, 4, "ubuntu", "IT-001", role="admin")
        result = compute_svc.action_vm(vm["vm_id"], "stop", role="operator")
        assert result["status"] == "stopped"

    def test_action_vm_start(self, compute_svc):
        """Start a stopped VM."""
        vm = compute_svc.create_vm("start-vm", 2, 4, "ubuntu", "IT-001", role="admin")
        compute_svc.action_vm(vm["vm_id"], "stop", role="operator")
        result = compute_svc.action_vm(vm["vm_id"], "start", role="operator")
        assert result["status"] == "running"

    def test_action_vm_terminate(self, compute_svc):
        """Terminate a VM."""
        vm = compute_svc.create_vm("term-vm", 2, 4, "ubuntu", "IT-001", role="admin")
        result = compute_svc.action_vm(vm["vm_id"], "terminate", role="operator")
        assert result["status"] == "terminated"

    def test_action_start_terminated_vm_fails(self, compute_svc):
        """Cannot start a terminated VM."""
        vm = compute_svc.create_vm("term-start", 2, 4, "ubuntu", "IT-001", role="admin")
        compute_svc.action_vm(vm["vm_id"], "terminate", role="operator")
        with pytest.raises(RuntimeError, match="terminated"):
            compute_svc.action_vm(vm["vm_id"], "start", role="operator")

    def test_action_stop_terminated_vm_fails(self, compute_svc):
        """Cannot stop a terminated VM."""
        vm = compute_svc.create_vm("term-stop", 2, 4, "ubuntu", "IT-001", role="admin")
        compute_svc.action_vm(vm["vm_id"], "terminate", role="operator")
        with pytest.raises(RuntimeError, match="terminated"):
            compute_svc.action_vm(vm["vm_id"], "stop", role="operator")

    def test_action_invalid_action(self, compute_svc):
        """Invalid action raises ValueError."""
        vm = compute_svc.create_vm("inv-action", 2, 4, "ubuntu", "IT-001", role="admin")
        with pytest.raises(ValueError, match="Invalid action"):
            compute_svc.action_vm(vm["vm_id"], "reboot", role="operator")

    def test_list_vms_all(self, compute_svc):
        """List all VMs returns correct count."""
        compute_svc.create_vm("list-vm-one", 2, 4, "ubuntu", "IT-001", role="admin")
        compute_svc.create_vm("list-vm-two", 2, 4, "ubuntu", "IT-002", role="admin")
        vms = compute_svc.list_vms(role="viewer")
        assert len(vms) == 2

    def test_list_vms_filtered_by_dept(self, compute_svc):
        """List VMs filtered by department."""
        compute_svc.create_vm("dept-vm-one", 2, 4, "ubuntu", "IT-001", role="admin")
        compute_svc.create_vm("dept-vm-two", 2, 4, "ubuntu", "MOD-12345", role="admin")
        vms = compute_svc.list_vms(department_code="IT-001", role="viewer")
        assert len(vms) == 1
        assert vms[0]["department_code"] == "IT-001"

    def test_create_vm_with_backend_callback(self, quota_mgr):
        """Backend callable is invoked on VM creation."""
        mock_backend = MagicMock()
        svc = ComputeProvisioningService(quota_mgr, backend=mock_backend)
        svc.create_vm("backend-vm", 2, 4, "ubuntu", "IT-001", role="admin")
        mock_backend.assert_called_once_with("create_vm", hostname="backend-vm")

    def test_resize_viewer_forbidden(self, compute_svc):
        """Viewer cannot resize VMs."""
        vm = compute_svc.create_vm("resize-perm", 2, 4, "ubuntu", "IT-001", role="admin")
        compute_svc.action_vm(vm["vm_id"], "stop", role="operator")
        with pytest.raises(PermissionError):
            compute_svc.resize_vm(vm["vm_id"], 4, 8, role="viewer")


# ═══════════════════════════════════════════════════════════════════════════
#  VolumeStorageService Tests
# ═══════════════════════════════════════════════════════════════════════════

class TestVolumeStorageService:
    """Test volume create, attach, detach, delete, list."""

    def test_create_volume_success(self, volume_svc):
        """Create a valid volume."""
        vol = volume_svc.create_volume("data-vol", 100, "ssd", "IT-001", role="admin")
        assert vol["status"] == "available"
        assert vol["size_gb"] == 100

    def test_create_volume_invalid_size(self, volume_svc):
        """Size out of range raises ValueError."""
        with pytest.raises(ValueError, match="Volume size"):
            volume_svc.create_volume("bad-vol", 0, "ssd", "IT-001", role="admin")

    def test_create_volume_invalid_type(self, volume_svc):
        """Invalid volume type raises ValueError."""
        with pytest.raises(ValueError, match="volume_type"):
            volume_svc.create_volume("bad-type", 100, "nvme", "IT-001", role="admin")

    def test_create_volume_viewer_forbidden(self, volume_svc):
        """Viewer cannot create volumes."""
        with pytest.raises(PermissionError):
            volume_svc.create_volume("perm-vol", 100, "ssd", "IT-001", role="viewer")

    def test_get_volume_success(self, volume_svc):
        """Get existing volume."""
        vol = volume_svc.create_volume("get-vol", 50, "hdd", "IT-001", role="admin")
        result = volume_svc.get_volume(vol["volume_id"], role="viewer")
        assert result["name"] == "get-vol"

    def test_get_volume_not_found(self, volume_svc):
        """Get non-existent volume raises KeyError."""
        with pytest.raises(KeyError, match="not found"):
            volume_svc.get_volume("vol-nonexistent", role="viewer")

    def test_attach_volume_success(self, volume_svc):
        """Attach available volume to VM."""
        vol = volume_svc.create_volume("attach-vol", 50, "ssd", "IT-001", role="admin")
        result = volume_svc.attach_volume(vol["volume_id"], "vm-123", role="operator")
        assert result["status"] == "in-use"
        assert result["attached_to"] == "vm-123"

    def test_attach_volume_already_attached(self, volume_svc):
        """Attaching an already-attached volume raises RuntimeError."""
        vol = volume_svc.create_volume("double-attach", 50, "ssd", "IT-001", role="admin")
        volume_svc.attach_volume(vol["volume_id"], "vm-123", role="operator")
        with pytest.raises(RuntimeError, match="not available"):
            volume_svc.attach_volume(vol["volume_id"], "vm-456", role="operator")

    def test_detach_volume_success(self, volume_svc):
        """Detach an attached volume."""
        vol = volume_svc.create_volume("detach-vol", 50, "ssd", "IT-001", role="admin")
        volume_svc.attach_volume(vol["volume_id"], "vm-123", role="operator")
        result = volume_svc.detach_volume(vol["volume_id"], role="operator")
        assert result["status"] == "available"
        assert result["attached_to"] is None

    def test_detach_volume_not_attached(self, volume_svc):
        """Detaching a non-attached volume raises RuntimeError."""
        vol = volume_svc.create_volume("not-attached", 50, "ssd", "IT-001", role="admin")
        with pytest.raises(RuntimeError, match="not attached"):
            volume_svc.detach_volume(vol["volume_id"], role="operator")

    def test_delete_volume_success(self, volume_svc):
        """Delete an available volume."""
        vol = volume_svc.create_volume("del-vol", 50, "ssd", "IT-001", role="admin")
        result = volume_svc.delete_volume(vol["volume_id"], "IT-001", role="admin")
        assert result["status"] == "deleted"

    def test_delete_attached_volume_fails(self, volume_svc):
        """Cannot delete an attached volume."""
        vol = volume_svc.create_volume("attached-del", 50, "ssd", "IT-001", role="admin")
        volume_svc.attach_volume(vol["volume_id"], "vm-123", role="operator")
        with pytest.raises(RuntimeError, match="detach first"):
            volume_svc.delete_volume(vol["volume_id"], "IT-001", role="admin")

    def test_delete_volume_viewer_forbidden(self, volume_svc):
        """Viewer cannot delete volumes."""
        vol = volume_svc.create_volume("perm-del", 50, "ssd", "IT-001", role="admin")
        with pytest.raises(PermissionError):
            volume_svc.delete_volume(vol["volume_id"], "IT-001", role="viewer")

    def test_list_volumes_all(self, volume_svc):
        """List all volumes."""
        volume_svc.create_volume("vol-one", 50, "ssd", "IT-001", role="admin")
        volume_svc.create_volume("vol-two", 100, "hdd", "IT-002", role="admin")
        vols = volume_svc.list_volumes(role="viewer")
        assert len(vols) == 2

    def test_list_volumes_filtered(self, volume_svc):
        """List volumes filtered by department."""
        volume_svc.create_volume("vol-dept1", 50, "ssd", "IT-001", role="admin")
        volume_svc.create_volume("vol-dept2", 100, "hdd", "MOD-12345", role="admin")
        vols = volume_svc.list_volumes(department_code="IT-001", role="viewer")
        assert len(vols) == 1
        assert vols[0]["department_code"] == "IT-001"

    def test_create_volume_large_size(self, volume_svc):
        """Create volume at a large but quota-safe size."""
        vol = volume_svc.create_volume("max-vol", 10000, "ssd", "IT-001", role="admin")
        assert vol["size_gb"] == 10000

    def test_create_volume_above_max_fails(self, volume_svc):
        """Volume size above 16384 fails."""
        with pytest.raises(ValueError):
            volume_svc.create_volume("over-max", 16385, "ssd", "IT-001", role="admin")


# ═══════════════════════════════════════════════════════════════════════════
#  NetworkSecurityService Tests
# ═══════════════════════════════════════════════════════════════════════════

class TestNetworkSecurityService:
    """Test firewall rule add, remove, list."""

    def test_add_rule_success(self, network_svc):
        """Add a valid firewall rule."""
        rule = network_svc.add_rule("ingress", "tcp", "443", "10.0.0.0/8", "allow", "IT-001", role="admin")
        assert rule["direction"] == "ingress"
        assert rule["protocol"] == "tcp"

    def test_add_rule_invalid_direction(self, network_svc):
        """Invalid direction raises ValueError."""
        with pytest.raises(ValueError, match="direction"):
            network_svc.add_rule("inbound", "tcp", "443", "10.0.0.0/8", "allow", "IT-001", role="admin")

    def test_add_rule_invalid_protocol(self, network_svc):
        """Invalid protocol raises ValueError."""
        with pytest.raises(ValueError, match="protocol"):
            network_svc.add_rule("ingress", "ftp", "21", "10.0.0.0/8", "allow", "IT-001", role="admin")

    def test_add_rule_invalid_action(self, network_svc):
        """Invalid action raises ValueError."""
        with pytest.raises(ValueError, match="action"):
            network_svc.add_rule("ingress", "tcp", "443", "10.0.0.0/8", "block", "IT-001", role="admin")

    def test_add_rule_invalid_cidr(self, network_svc):
        """Invalid CIDR raises ValueError."""
        with pytest.raises(ValueError):
            network_svc.add_rule("ingress", "tcp", "443", "not-a-cidr", "allow", "IT-001", role="admin")

    def test_add_rule_viewer_forbidden(self, network_svc):
        """Viewer cannot add firewall rules."""
        with pytest.raises(PermissionError):
            network_svc.add_rule("ingress", "tcp", "443", "10.0.0.0/8", "allow", "IT-001", role="viewer")

    def test_remove_rule_success(self, network_svc):
        """Remove an existing rule."""
        rule = network_svc.add_rule("egress", "udp", "53", "0.0.0.0/0", "allow", "IT-001", role="admin")
        removed = network_svc.remove_rule(rule["rule_id"], role="admin")
        assert removed["rule_id"] == rule["rule_id"]

    def test_remove_rule_not_found(self, network_svc):
        """Remove non-existent rule raises KeyError."""
        with pytest.raises(KeyError, match="not found"):
            network_svc.remove_rule("rule-nonexistent", role="admin")

    def test_remove_rule_viewer_forbidden(self, network_svc):
        """Viewer cannot remove rules."""
        rule = network_svc.add_rule("ingress", "tcp", "80", "10.0.0.0/8", "allow", "IT-001", role="admin")
        with pytest.raises(PermissionError):
            network_svc.remove_rule(rule["rule_id"], role="viewer")

    def test_list_rules_all(self, network_svc):
        """List all rules."""
        network_svc.add_rule("ingress", "tcp", "443", "10.0.0.0/8", "allow", "IT-001", role="admin")
        network_svc.add_rule("egress", "udp", "53", "0.0.0.0/0", "allow", "IT-002", role="admin")
        rules = network_svc.list_rules(role="viewer")
        assert len(rules) == 2

    def test_list_rules_filtered(self, network_svc):
        """List rules filtered by department."""
        network_svc.add_rule("ingress", "tcp", "443", "10.0.0.0/8", "allow", "IT-001", role="admin")
        network_svc.add_rule("egress", "udp", "53", "0.0.0.0/0", "allow", "MOD-12345", role="admin")
        rules = network_svc.list_rules(department_code="IT-001", role="viewer")
        assert len(rules) == 1
        assert rules[0]["department_code"] == "IT-001"

    def test_add_egress_deny_rule(self, network_svc):
        """Add an egress deny rule."""
        rule = network_svc.add_rule("egress", "tcp", "25", "0.0.0.0/0", "deny", "IT-001", role="admin")
        assert rule["action"] == "deny"
        assert rule["direction"] == "egress"

    def test_add_icmp_rule(self, network_svc):
        """Add an ICMP rule."""
        rule = network_svc.add_rule("ingress", "icmp", "0", "192.168.0.0/16", "allow", "IT-001", role="admin")
        assert rule["protocol"] == "icmp"


# ═══════════════════════════════════════════════════════════════════════════
#  HTTP Endpoint Integration Tests (via test_client)
# ═══════════════════════════════════════════════════════════════════════════

class TestComputeEndpoints:
    """Test /api/v1/compute/* HTTP endpoints."""

    def test_list_vms_endpoint(self, client):
        resp = client.get("/api/v1/compute/vms", headers={"X-Role": "admin"})
        assert resp.status_code == 200

    def test_create_vm_endpoint(self, client):
        resp = client.post(
            "/api/v1/compute/vms",
            json={"hostname": "api-vm-one", "vcpus": 2, "ram_gb": 4, "image": "ubuntu", "department_code": "IT-001"},
            headers={"X-Role": "admin"},
        )
        assert resp.status_code == 201
        assert resp.get_json()["hostname"] == "api-vm-one"

    def test_create_vm_bad_payload(self, client):
        resp = client.post(
            "/api/v1/compute/vms",
            json={"hostname": "x", "vcpus": 2, "ram_gb": 4, "image": "ubuntu", "department_code": "IT-001"},
            headers={"X-Role": "admin"},
        )
        assert resp.status_code == 400

    def test_create_vm_forbidden(self, client):
        resp = client.post(
            "/api/v1/compute/vms",
            json={"hostname": "perm-vm", "vcpus": 2, "ram_gb": 4, "image": "ubuntu", "department_code": "IT-001"},
            headers={"X-Role": "viewer"},
        )
        assert resp.status_code == 403

    def test_get_vm_not_found(self, client):
        resp = client.get("/api/v1/compute/vms/vm-nonexistent", headers={"X-Role": "admin"})
        assert resp.status_code == 404

    def test_put_vm_not_found(self, client):
        resp = client.put(
            "/api/v1/compute/vms/vm-nonexistent",
            json={"vcpus": 4, "ram_gb": 8},
            headers={"X-Role": "admin"},
        )
        assert resp.status_code == 404

    def test_delete_vm_not_found(self, client):
        resp = client.delete("/api/v1/compute/vms/vm-nonexistent", headers={"X-Role": "admin"})
        assert resp.status_code == 404

    def test_vm_action_endpoint_not_found(self, client):
        resp = client.post(
            "/api/v1/compute/vms/vm-nonexistent/action",
            json={"action": "start"},
            headers={"X-Role": "admin"},
        )
        assert resp.status_code == 404

    def test_vm_action_forbidden(self, client):
        resp = client.post(
            "/api/v1/compute/vms/vm-nonexistent/action",
            json={"action": "start"},
            headers={"X-Role": "viewer"},
        )
        assert resp.status_code == 403

    def test_list_vms_forbidden(self, client):
        resp = client.get("/api/v1/compute/vms", headers={"X-Role": "auditor"})
        assert resp.status_code == 200  # auditor has read

    def test_get_vm_forbidden(self, client):
        resp = client.get("/api/v1/compute/vms/vm-123")
        # default role is viewer which has read
        assert resp.status_code in (200, 404)

    def test_delete_vm_forbidden(self, client):
        resp = client.delete("/api/v1/compute/vms/vm-123", headers={"X-Role": "viewer"})
        assert resp.status_code == 403


class TestStorageEndpoints:
    """Test /api/v1/storage/* HTTP endpoints."""

    def test_list_volumes_endpoint(self, client):
        resp = client.get("/api/v1/storage/volumes", headers={"X-Role": "admin"})
        assert resp.status_code == 200

    def test_create_volume_endpoint(self, client):
        resp = client.post(
            "/api/v1/storage/volumes",
            json={"name": "api-vol", "size_gb": 100, "volume_type": "ssd", "department_code": "IT-001"},
            headers={"X-Role": "admin"},
        )
        assert resp.status_code == 201

    def test_create_volume_bad_type(self, client):
        resp = client.post(
            "/api/v1/storage/volumes",
            json={"name": "bad-vol", "size_gb": 100, "volume_type": "flash", "department_code": "IT-001"},
            headers={"X-Role": "admin"},
        )
        assert resp.status_code == 400

    def test_create_volume_forbidden(self, client):
        resp = client.post(
            "/api/v1/storage/volumes",
            json={"name": "perm-vol", "size_gb": 100, "volume_type": "ssd", "department_code": "IT-001"},
            headers={"X-Role": "viewer"},
        )
        assert resp.status_code == 403

    def test_get_volume_not_found(self, client):
        resp = client.get("/api/v1/storage/volumes/vol-nonexistent", headers={"X-Role": "admin"})
        assert resp.status_code == 404

    def test_delete_volume_not_found(self, client):
        resp = client.delete(
            "/api/v1/storage/volumes/vol-nonexistent",
            json={"department_code": "IT-001"},
            headers={"X-Role": "admin"},
        )
        assert resp.status_code == 404

    def test_attach_volume_not_found(self, client):
        resp = client.post(
            "/api/v1/storage/volumes/vol-nonexistent/attach",
            json={"vm_id": "vm-123"},
            headers={"X-Role": "admin"},
        )
        assert resp.status_code == 404

    def test_detach_volume_not_found(self, client):
        resp = client.post(
            "/api/v1/storage/volumes/vol-nonexistent/detach",
            json={},
            headers={"X-Role": "admin"},
        )
        assert resp.status_code == 404

    def test_list_volumes_forbidden(self, client):
        # auditor has read, so should get 200
        resp = client.get("/api/v1/storage/volumes", headers={"X-Role": "auditor"})
        assert resp.status_code == 200

    def test_attach_volume_forbidden(self, client):
        resp = client.post(
            "/api/v1/storage/volumes/vol-123/attach",
            json={"vm_id": "vm-123"},
            headers={"X-Role": "viewer"},
        )
        assert resp.status_code == 403

    def test_detach_volume_forbidden(self, client):
        resp = client.post(
            "/api/v1/storage/volumes/vol-123/detach",
            json={},
            headers={"X-Role": "viewer"},
        )
        assert resp.status_code == 403


class TestNetworkEndpoints:
    """Test /api/v1/network/* HTTP endpoints."""

    def test_list_rules_endpoint(self, client):
        resp = client.get("/api/v1/network/rules", headers={"X-Role": "admin"})
        assert resp.status_code == 200

    def test_create_rule_endpoint(self, client):
        resp = client.post(
            "/api/v1/network/rules",
            json={
                "direction": "ingress", "protocol": "tcp", "port_range": "443",
                "cidr_block": "10.0.0.0/8", "action": "allow", "department_code": "IT-001",
            },
            headers={"X-Role": "admin"},
        )
        assert resp.status_code == 201

    def test_create_rule_bad_cidr(self, client):
        resp = client.post(
            "/api/v1/network/rules",
            json={
                "direction": "ingress", "protocol": "tcp", "port_range": "443",
                "cidr_block": "bad-cidr", "action": "allow", "department_code": "IT-001",
            },
            headers={"X-Role": "admin"},
        )
        assert resp.status_code == 400

    def test_create_rule_forbidden(self, client):
        resp = client.post(
            "/api/v1/network/rules",
            json={
                "direction": "ingress", "protocol": "tcp", "port_range": "443",
                "cidr_block": "10.0.0.0/8", "action": "allow", "department_code": "IT-001",
            },
            headers={"X-Role": "viewer"},
        )
        assert resp.status_code == 403

    def test_delete_rule_not_found(self, client):
        resp = client.delete("/api/v1/network/rules/rule-nonexistent", headers={"X-Role": "admin"})
        assert resp.status_code == 404

    def test_delete_rule_forbidden(self, client):
        resp = client.delete("/api/v1/network/rules/rule-123", headers={"X-Role": "viewer"})
        assert resp.status_code == 403


class TestQuotaEndpoints:
    """Test /api/v1/quota/* HTTP endpoints."""

    def test_get_quota_valid_dept(self, client):
        resp = client.get("/api/v1/quota/IT-001")
        assert resp.status_code == 200
        data = resp.get_json()
        assert "vcpu_limit" in data

    def test_get_quota_invalid_dept(self, client):
        resp = client.get("/api/v1/quota/INVALID!!!")
        assert resp.status_code == 400


class TestEndpointIntegrationFlows:
    """Full create-use-delete lifecycle flows via HTTP to cover resource.py branches."""

    def test_vm_full_lifecycle(self, client):
        """Create -> get -> stop -> resize -> start -> terminate a VM."""
        # Create
        r = client.post("/api/v1/compute/vms",
                        json={"hostname": "lifecycle-vm", "vcpus": 2, "ram_gb": 4,
                              "image": "ubuntu", "department_code": "IT-001"},
                        headers={"X-Role": "admin"})
        assert r.status_code == 201
        vm_id = r.get_json()["vm_id"]

        # Get
        r = client.get(f"/api/v1/compute/vms/{vm_id}", headers={"X-Role": "admin"})
        assert r.status_code == 200

        # Stop via action
        r = client.post(f"/api/v1/compute/vms/{vm_id}/action",
                        json={"action": "stop"}, headers={"X-Role": "operator"})
        assert r.status_code == 200

        # Resize (PUT)
        r = client.put(f"/api/v1/compute/vms/{vm_id}",
                       json={"vcpus": 4, "ram_gb": 8}, headers={"X-Role": "operator"})
        assert r.status_code == 200
        assert r.get_json()["vcpus"] == 4

        # Start via action
        r = client.post(f"/api/v1/compute/vms/{vm_id}/action",
                        json={"action": "start"}, headers={"X-Role": "operator"})
        assert r.status_code == 200

        # Terminate (DELETE)
        r = client.delete(f"/api/v1/compute/vms/{vm_id}", headers={"X-Role": "admin"})
        assert r.status_code == 200

    def test_volume_full_lifecycle(self, client):
        """Create -> attach -> detach -> delete a volume."""
        # Create
        r = client.post("/api/v1/storage/volumes",
                        json={"name": "lifecycle-vol", "size_gb": 50, "volume_type": "ssd",
                              "department_code": "IT-001"},
                        headers={"X-Role": "admin"})
        assert r.status_code == 201
        vol_id = r.get_json()["volume_id"]

        # Get
        r = client.get(f"/api/v1/storage/volumes/{vol_id}", headers={"X-Role": "admin"})
        assert r.status_code == 200

        # Attach
        r = client.post(f"/api/v1/storage/volumes/{vol_id}/attach",
                        json={"vm_id": "vm-fake-123"}, headers={"X-Role": "operator"})
        assert r.status_code == 200

        # Detach
        r = client.post(f"/api/v1/storage/volumes/{vol_id}/detach",
                        json={}, headers={"X-Role": "operator"})
        assert r.status_code == 200

        # Delete
        r = client.delete(f"/api/v1/storage/volumes/{vol_id}",
                          json={"department_code": "IT-001"}, headers={"X-Role": "admin"})
        assert r.status_code == 200

    def test_firewall_rule_full_lifecycle(self, client):
        """Create -> list -> delete a firewall rule."""
        # Create
        r = client.post("/api/v1/network/rules",
                        json={"direction": "ingress", "protocol": "tcp", "port_range": "443",
                              "cidr_block": "10.0.0.0/8", "action": "allow",
                              "department_code": "IT-001"},
                        headers={"X-Role": "admin"})
        assert r.status_code == 201
        rule_id = r.get_json()["rule_id"]

        # List
        r = client.get("/api/v1/network/rules", headers={"X-Role": "admin"})
        assert r.status_code == 200

        # Delete
        r = client.delete(f"/api/v1/network/rules/{rule_id}", headers={"X-Role": "admin"})
        assert r.status_code == 200

    def test_vm_resize_running_returns_409(self, client):
        """Resizing a running VM returns 409 Conflict."""
        r = client.post("/api/v1/compute/vms",
                        json={"hostname": "resize-conflict", "vcpus": 2, "ram_gb": 4,
                              "image": "ubuntu", "department_code": "IT-002"},
                        headers={"X-Role": "admin"})
        vm_id = r.get_json()["vm_id"]
        r = client.put(f"/api/v1/compute/vms/{vm_id}",
                       json={"vcpus": 4, "ram_gb": 8}, headers={"X-Role": "operator"})
        assert r.status_code == 409

    def test_vm_action_invalid_returns_400(self, client):
        """Invalid VM action returns 400."""
        r = client.post("/api/v1/compute/vms",
                        json={"hostname": "action-bad", "vcpus": 2, "ram_gb": 4,
                              "image": "ubuntu", "department_code": "IT-003"},
                        headers={"X-Role": "admin"})
        vm_id = r.get_json()["vm_id"]
        r = client.post(f"/api/v1/compute/vms/{vm_id}/action",
                        json={"action": "reboot"}, headers={"X-Role": "operator"})
        assert r.status_code == 400

    def test_vm_terminate_then_start_returns_409(self, client):
        """Starting a terminated VM returns 409."""
        r = client.post("/api/v1/compute/vms",
                        json={"hostname": "term-start", "vcpus": 2, "ram_gb": 4,
                              "image": "ubuntu", "department_code": "IT-004"},
                        headers={"X-Role": "admin"})
        vm_id = r.get_json()["vm_id"]
        client.delete(f"/api/v1/compute/vms/{vm_id}", headers={"X-Role": "admin"})
        r = client.post(f"/api/v1/compute/vms/{vm_id}/action",
                        json={"action": "start"}, headers={"X-Role": "operator"})
        assert r.status_code == 409

    def test_volume_delete_attached_returns_409(self, client):
        """Deleting an attached volume returns 409."""
        r = client.post("/api/v1/storage/volumes",
                        json={"name": "del-attached", "size_gb": 10, "volume_type": "ssd",
                              "department_code": "IT-005"},
                        headers={"X-Role": "admin"})
        vol_id = r.get_json()["volume_id"]
        client.post(f"/api/v1/storage/volumes/{vol_id}/attach",
                    json={"vm_id": "vm-999"}, headers={"X-Role": "operator"})
        r = client.delete(f"/api/v1/storage/volumes/{vol_id}",
                          json={"department_code": "IT-005"}, headers={"X-Role": "admin"})
        assert r.status_code == 409

    def test_volume_attach_already_attached_returns_409(self, client):
        """Attaching an already-attached volume returns 409."""
        r = client.post("/api/v1/storage/volumes",
                        json={"name": "dbl-attach", "size_gb": 10, "volume_type": "ssd",
                              "department_code": "IT-006"},
                        headers={"X-Role": "admin"})
        vol_id = r.get_json()["volume_id"]
        client.post(f"/api/v1/storage/volumes/{vol_id}/attach",
                    json={"vm_id": "vm-aaa"}, headers={"X-Role": "operator"})
        r = client.post(f"/api/v1/storage/volumes/{vol_id}/attach",
                        json={"vm_id": "vm-bbb"}, headers={"X-Role": "operator"})
        assert r.status_code == 409

    def test_volume_detach_not_attached_returns_409(self, client):
        """Detaching a non-attached volume returns 409."""
        r = client.post("/api/v1/storage/volumes",
                        json={"name": "not-att", "size_gb": 10, "volume_type": "ssd",
                              "department_code": "IT-007"},
                        headers={"X-Role": "admin"})
        vol_id = r.get_json()["volume_id"]
        r = client.post(f"/api/v1/storage/volumes/{vol_id}/detach",
                        json={}, headers={"X-Role": "operator"})
        assert r.status_code == 409

    def test_list_vms_with_dept_filter(self, client):
        """List VMs with department_code query param."""
        r = client.get("/api/v1/compute/vms?department_code=IT-001",
                       headers={"X-Role": "admin"})
        assert r.status_code == 200

    def test_list_volumes_with_dept_filter(self, client):
        """List volumes with department_code query param."""
        r = client.get("/api/v1/storage/volumes?department_code=IT-001",
                       headers={"X-Role": "admin"})
        assert r.status_code == 200

    def test_list_rules_with_dept_filter(self, client):
        """List rules with department_code query param."""
        r = client.get("/api/v1/network/rules?department_code=IT-001",
                       headers={"X-Role": "admin"})
        assert r.status_code == 200

    def test_delete_volume_forbidden_endpoint(self, client):
        """Viewer cannot delete volume via endpoint."""
        r = client.post("/api/v1/storage/volumes",
                        json={"name": "forbid-del", "size_gb": 10, "volume_type": "ssd",
                              "department_code": "IT-008"},
                        headers={"X-Role": "admin"})
        vol_id = r.get_json()["volume_id"]
        r = client.delete(f"/api/v1/storage/volumes/{vol_id}",
                          json={"department_code": "IT-008"}, headers={"X-Role": "viewer"})
        assert r.status_code == 403


# ═══════════════════════════════════════════════════════════════════════════
#  AuthTokenService & Boundary / Upstream 502 Service Tests
# ═══════════════════════════════════════════════════════════════════════════

class TestAuthTokenService:
    """Test AuthTokenService: issue_token and validate_token."""

    def test_issue_token_success(self):
        svc = AuthTokenService()
        res = svc.issue_token("nic-admin", "admin@cloud2026", "IT-001")
        assert res["token_type"] == "Bearer"
        assert res["role"] == "admin"
        assert res["expires_in"] == 3600
        assert res["access_token"].startswith("nic-")

    def test_validate_token_success(self):
        svc = AuthTokenService()
        res = svc.issue_token("dept-operator", "operator@cloud2026", "MOD-12345")
        identity = svc.validate_token(res["access_token"])
        assert identity["role"] == "operator"
        assert identity["department_code"] == "MOD-12345"

    def test_issue_token_invalid_credentials(self):
        svc = AuthTokenService()
        with pytest.raises(AuthenticationError, match="Invalid username or password"):
            svc.issue_token("nic-admin", "wrong-password", "IT-001")

    def test_issue_token_missing_fields(self):
        svc = AuthTokenService()
        with pytest.raises(ValueError, match="required"):
            svc.issue_token("", "", "IT-001")
        with pytest.raises(ValueError, match="required"):
            svc.issue_token("", "admin@cloud2026", "IT-001")
        with pytest.raises(ValueError, match="required"):
            svc.issue_token("nic-admin", "", "IT-001")

    def test_validate_token_invalid_raises(self):
        svc = AuthTokenService()
        with pytest.raises(AuthenticationError, match="Invalid or expired"):
            svc.validate_token("bad-token-xyz")

    def test_issue_token_with_backend_success(self):
        backend = MagicMock(return_value={"access_token": "ext-123", "token_type": "Bearer", "expires_in": 900, "role": "admin"})
        svc = AuthTokenService(backend=backend)
        res = svc.issue_token("user", "pass", "IT-001")
        assert res["access_token"] == "ext-123"
        backend.assert_called_once()

    def test_issue_token_with_backend_auth_error(self):
        backend = MagicMock(side_effect=AuthenticationError("Rejected"))
        svc = AuthTokenService(backend=backend)
        with pytest.raises(AuthenticationError, match="Rejected"):
            svc.issue_token("user", "pass", "IT-001")

    def test_issue_token_with_backend_upstream_failure(self):
        backend = MagicMock(side_effect=ConnectionError("IDP unreachable"))
        svc = AuthTokenService(backend=backend)
        with pytest.raises(UpstreamHypervisorError, match="Identity provider error"):
            svc.issue_token("user", "pass", "IT-001")


class TestServiceBoundariesAndUpstreamFailures:
    """Test boundary limits, quota rollback, and simulated hypervisor failures (502)."""

    def test_quota_exact_upper_boundary_succeeds(self, quota_mgr):
        res = quota_mgr.reserve("IT-001", {"vcpu": 128, "ram_gb": 512, "storage_gb": 10240})
        assert res["within_limits"] is True
        with pytest.raises(QuotaExceededError):
            quota_mgr.reserve("IT-001", {"vcpu": 1, "ram_gb": 0, "storage_gb": 0})

    def test_quota_backend_remote_dict_and_failure(self):
        qm_ok = QuotaManager(backend=MagicMock(return_value={"vcpu": 8, "ram_gb": 16, "storage_gb": 100}))
        assert qm_ok.get_usage("IT-001")["vcpu"] == 8

        qm_none = QuotaManager(backend=MagicMock(return_value=None))
        assert qm_none.get_usage("IT-001") == {"vcpu": 0, "ram_gb": 0, "storage_gb": 0}

        qm_fail = QuotaManager(backend=MagicMock(side_effect=TimeoutError("DB timeout")))
        with pytest.raises(UpstreamHypervisorError, match="Quota backend error"):
            qm_fail.get_usage("IT-001")

    def test_compute_boundaries_min_and_max(self, quota_mgr):
        svc = ComputeProvisioningService(quota_mgr)
        vm_min = svc.create_vm("min-vm", 1, 1, "alpine", "IT-001", role="admin")
        vm_max = svc.create_vm("max-vm", 64, 256, "ubuntu", "IT-001", role="admin")
        assert vm_min["vcpus"] == 1
        assert vm_max["ram_gb"] == 256
        svc.action_vm(vm_min["vm_id"], "stop", role="operator")
        resized_min = svc.resize_vm(vm_min["vm_id"], 1, 1, role="operator")
        assert resized_min["vcpus"] == 1 and resized_min["ram_gb"] == 1
        svc.action_vm(vm_max["vm_id"], "stop", role="operator")
        resized = svc.resize_vm(vm_max["vm_id"], 64, 256, role="operator")
        assert resized["vcpus"] == 64 and resized["ram_gb"] == 256

    def test_compute_create_backend_failure_rolls_back_quota(self, quota_mgr):
        backend = MagicMock(side_effect=ConnectionError("Hypervisor down"))
        svc = ComputeProvisioningService(quota_mgr, backend=backend)
        with pytest.raises(UpstreamHypervisorError, match="Hypervisor failure"):
            svc.create_vm("fail-vm", 8, 16, "ubuntu", "IT-001", role="admin")
        assert quota_mgr.get_usage("IT-001") == {"vcpu": 0, "ram_gb": 0, "storage_gb": 0}

    def test_compute_resize_quota_exceeded_restores_old_quota(self, quota_mgr):
        svc = ComputeProvisioningService(quota_mgr)
        svc.create_vm("vm-one", 64, 256, "ubuntu", "IT-001", role="admin")
        svc.create_vm("vm-two", 48, 192, "ubuntu", "IT-001", role="admin")
        vm_tiny = svc.create_vm("vm-tiny", 8, 32, "ubuntu", "IT-001", role="admin")
        svc.action_vm(vm_tiny["vm_id"], "stop", role="operator")
        # Current usage: 120 vcpu, 480 ram. Resizing vm_tiny to 64 vcpu -> 112 + 64 = 176 > 128!
        with pytest.raises(QuotaExceededError):
            svc.resize_vm(vm_tiny["vm_id"], 64, 64, role="operator")
        assert quota_mgr.get_usage("IT-001")["vcpu"] == 120
        assert quota_mgr.get_usage("IT-001")["ram_gb"] == 480

    def test_compute_resize_backend_failure_restores_quota(self, quota_mgr):
        backend = MagicMock()
        svc = ComputeProvisioningService(quota_mgr, backend=backend)
        vm = svc.create_vm("res-fail", 4, 8, "ubuntu", "IT-001", role="admin")
        svc.action_vm(vm["vm_id"], "stop", role="operator")
        backend.side_effect = TimeoutError("Hypervisor resize timeout")
        with pytest.raises(UpstreamHypervisorError):
            svc.resize_vm(vm["vm_id"], 16, 32, role="operator")
        assert quota_mgr.get_usage("IT-001")["vcpu"] == 4

    def test_compute_action_backend_failure(self, quota_mgr):
        backend = MagicMock()
        svc = ComputeProvisioningService(quota_mgr, backend=backend)
        vm = svc.create_vm("act-fail", 2, 4, "ubuntu", "IT-001", role="admin")
        backend.side_effect = RuntimeError("Node unreachable")
        with pytest.raises(UpstreamHypervisorError):
            svc.action_vm(vm["vm_id"], "stop", role="operator")

    def test_volume_boundaries_and_backend_failure_rollback(self):
        mock_quota = MagicMock(spec=QuotaManager)
        svc_boundary = VolumeStorageService(mock_quota)
        vol_min = svc_boundary.create_volume("min-vol", 1, "hdd", "IT-001", role="admin")
        vol_max = svc_boundary.create_volume("max-vol", 16384, "ssd", "IT-001", role="admin")
        assert vol_min["size_gb"] == 1
        assert vol_max["size_gb"] == 16384

        qm = QuotaManager()
        backend = MagicMock(side_effect=ConnectionError("SAN array down"))
        svc_fail = VolumeStorageService(qm, backend=backend)
        with pytest.raises(UpstreamHypervisorError, match="Storage backend failure"):
            svc_fail.create_volume("fail-vol", 200, "ssd", "IT-001", role="admin")
        assert qm.get_usage("IT-001")["storage_gb"] == 0

    def test_network_backend_failure(self):
        backend = MagicMock(side_effect=ConnectionError("SDN controller offline"))
        svc = NetworkSecurityService(backend=backend)
        with pytest.raises(UpstreamHypervisorError, match="Network controller failure"):
            svc.add_rule("ingress", "tcp", "443", "10.0.0.0/8", "allow", "IT-001", role="admin")


# ═══════════════════════════════════════════════════════════════════════════
#  Mocked-Service Flask-RESTX Resource Tests (Every Resource & HTTP Method)
# ═══════════════════════════════════════════════════════════════════════════

class TestMockedResourceClasses:
    """Test every Flask-RESTX Resource class and HTTP method with mocked services."""

    def test_auth_token_resource_post_200_401_400_502(self, client, mocker):
        mock_auth = mocker.patch("app.resources._auth_svc")
        mock_auth.issue_token.return_value = {
            "access_token": "tok-1", "token_type": "Bearer", "expires_in": 3600, "role": "admin"
        }
        r = client.post("/api/v1/auth/token", json={"username": "u", "password": "p", "department_code": "IT-001"})
        assert r.status_code == 200
        assert r.get_json()["access_token"] == "tok-1"

        mock_auth.issue_token.side_effect = AuthenticationError("Bad credentials")
        assert client.post("/api/v1/auth/token", json={"username": "u", "password": "x", "department_code": "IT-001"}).status_code == 401

        mock_auth.issue_token.side_effect = ValueError("Invalid dept")
        assert client.post("/api/v1/auth/token", json={"username": "u", "password": "p", "department_code": "BAD"}).status_code == 400

        mock_auth.issue_token.side_effect = UpstreamHypervisorError("IDP down")
        assert client.post("/api/v1/auth/token", json={"username": "u", "password": "p", "department_code": "IT-001"}).status_code == 502

    def test_bearer_auth_401_and_valid_token(self, client, mocker):
        mock_auth = mocker.patch("app.resources._auth_svc")
        mock_compute = mocker.patch("app.resources._compute_svc")
        mock_compute.list_vms.return_value = [{"vm_id": "vm-1"}]

        # Non-Bearer header -> 401
        r = client.get("/api/v1/compute/vms", headers={"Authorization": "Basic abc"})
        assert r.status_code == 401

        # Invalid Bearer token -> 401
        mock_auth.validate_token.side_effect = AuthenticationError("Expired")
        r = client.get("/api/v1/compute/vms", headers={"Authorization": "Bearer dead"})
        assert r.status_code == 401

        # Valid Bearer token -> 200
        mock_auth.validate_token.side_effect = None
        mock_auth.validate_token.return_value = {"role": "admin"}
        r = client.get("/api/v1/compute/vms", headers={"Authorization": "Bearer valid-tok"})
        assert r.status_code == 200
        mock_compute.list_vms.assert_called_with(department_code=None, role="admin")

    def test_vm_list_resource_get_post_mocked(self, client, mocker):
        mock_svc = mocker.patch("app.resources._compute_svc")
        mock_svc.list_vms.return_value = [{"vm_id": "vm-1"}]
        assert client.get("/api/v1/compute/vms?department_code=IT-001", headers={"X-Role": "admin"}).status_code == 200

        mock_svc.create_vm.return_value = {"vm_id": "vm-2", "status": "running"}
        assert client.post("/api/v1/compute/vms", json={"hostname": "h1", "vcpus": 2, "ram_gb": 4, "image": "ubuntu", "department_code": "IT-001"}, headers={"X-Role": "admin"}).status_code == 201

        mock_svc.create_vm.side_effect = QuotaExceededError("Quota exceeded")
        assert client.post("/api/v1/compute/vms", json={"hostname": "h1", "vcpus": 2, "ram_gb": 4, "image": "ubuntu", "department_code": "IT-001"}, headers={"X-Role": "admin"}).status_code == 409

        mock_svc.create_vm.side_effect = UpstreamHypervisorError("Hypervisor down")
        assert client.post("/api/v1/compute/vms", json={"hostname": "h1", "vcpus": 2, "ram_gb": 4, "image": "ubuntu", "department_code": "IT-001"}, headers={"X-Role": "admin"}).status_code == 502

    def test_vm_resource_get_put_delete_and_action_mocked(self, client, mocker):
        mock_svc = mocker.patch("app.resources._compute_svc")
        mock_svc.get_vm.return_value = {"vm_id": "vm-1"}
        assert client.get("/api/v1/compute/vms/vm-1", headers={"X-Role": "viewer"}).status_code == 200

        mock_svc.resize_vm.return_value = {"vm_id": "vm-1", "vcpus": 8}
        assert client.put("/api/v1/compute/vms/vm-1", json={"vcpus": 8, "ram_gb": 16}, headers={"X-Role": "operator"}).status_code == 200

        mock_svc.resize_vm.side_effect = QuotaExceededError("Quota full")
        assert client.put("/api/v1/compute/vms/vm-1", json={"vcpus": 8, "ram_gb": 16}, headers={"X-Role": "operator"}).status_code == 409

        mock_svc.action_vm.return_value = {"vm_id": "vm-1", "status": "terminated"}
        assert client.delete("/api/v1/compute/vms/vm-1", headers={"X-Role": "admin"}).status_code == 200

        mock_svc.action_vm.side_effect = UpstreamHypervisorError("Node 502")
        assert client.post("/api/v1/compute/vms/vm-1/action", json={"action": "start"}, headers={"X-Role": "operator"}).status_code == 502

    def test_volume_resources_mocked(self, client, mocker):
        mock_svc = mocker.patch("app.resources._volume_svc")
        mock_svc.list_volumes.return_value = []
        assert client.get("/api/v1/storage/volumes", headers={"X-Role": "admin"}).status_code == 200

        mock_svc.create_volume.return_value = {"volume_id": "vol-1"}
        assert client.post("/api/v1/storage/volumes", json={"name": "v1", "size_gb": 10, "volume_type": "ssd", "department_code": "IT-001"}, headers={"X-Role": "admin"}).status_code == 201

        mock_svc.create_volume.side_effect = QuotaExceededError("Storage full")
        assert client.post("/api/v1/storage/volumes", json={"name": "v1", "size_gb": 10, "volume_type": "ssd", "department_code": "IT-001"}, headers={"X-Role": "admin"}).status_code == 409

        mock_svc.get_volume.return_value = {"volume_id": "vol-1"}
        assert client.get("/api/v1/storage/volumes/vol-1", headers={"X-Role": "viewer"}).status_code == 200

        mock_svc.attach_volume.return_value = {"volume_id": "vol-1", "status": "in-use"}
        assert client.post("/api/v1/storage/volumes/vol-1/attach", json={"vm_id": "vm-1"}, headers={"X-Role": "operator"}).status_code == 200

        mock_svc.detach_volume.return_value = {"volume_id": "vol-1", "status": "available"}
        assert client.post("/api/v1/storage/volumes/vol-1/detach", json={}, headers={"X-Role": "operator"}).status_code == 200

        mock_svc.delete_volume.side_effect = UpstreamHypervisorError("SAN error")
        assert client.delete("/api/v1/storage/volumes/vol-1", json={"department_code": "IT-001"}, headers={"X-Role": "admin"}).status_code == 502

    def test_network_and_quota_resources_mocked(self, client, mocker):
        mock_net = mocker.patch("app.resources._network_svc")
        mock_net.list_rules.return_value = []
        assert client.get("/api/v1/network/rules", headers={"X-Role": "viewer"}).status_code == 200

        mock_net.add_rule.side_effect = UpstreamHypervisorError("SDN 502")
        assert client.post("/api/v1/network/rules", json={"direction": "ingress", "protocol": "tcp", "port_range": "443", "cidr_block": "10.0.0.0/8", "action": "allow", "department_code": "IT-001"}, headers={"X-Role": "admin"}).status_code == 502

        mock_net.remove_rule.return_value = {"rule_id": "rule-1"}
        assert client.delete("/api/v1/network/rules/rule-1", headers={"X-Role": "admin"}).status_code == 200

        mock_qm = mocker.patch("app.resources._quota_mgr")
        mock_qm.get_usage.return_value = {"vcpu": 4, "ram_gb": 8, "storage_gb": 100}
        r = client.get("/api/v1/quota/IT-001")
        assert r.status_code == 200
        assert r.get_json()["vcpu_used"] == 4

        mock_qm.get_usage.side_effect = UpstreamHypervisorError("Quota API 502")
        assert client.get("/api/v1/quota/IT-001").status_code == 502
