"""
Backend Service Classes
========================
Business-logic layer with clean dependency injection for cloud
hypervisor / API calls. Each service class accepts a 'backend' callable
that can be mocked in tests.
"""

import uuid

from app.validators import (
    validate_vm_hostname,
    validate_cidr_block,
    check_rbac_permission,
    calculate_resource_quota_usage,
    normalize_project_code,
)


class AuthenticationError(PermissionError):
    """Raised when authentication credentials or tokens are invalid (HTTP 401)."""


class QuotaExceededError(PermissionError):
    """Raised when a department resource quota limit is exceeded (HTTP 409)."""


class UpstreamHypervisorError(RuntimeError):
    """Raised when an upstream cloud hypervisor/API call fails (HTTP 502)."""


# ═══════════════════════════════════════════════════════════════════════════
#  Auth Token Service
# ═══════════════════════════════════════════════════════════════════════════

class AuthTokenService:
    """Issues and validates portal authentication tokens."""

    DEFAULT_USERS = {
        "nic-admin": ("admin@cloud2026", "admin"),
        "dept-operator": ("operator@cloud2026", "operator"),
        "dept-viewer": ("viewer@cloud2026", "viewer"),
        "gov-auditor": ("auditor@cloud2026", "auditor"),
    }

    def __init__(self, backend=None):
        self._backend = backend
        self._active_tokens = {}

    def issue_token(self, username: str, password: str,
                    department_code: str) -> dict:
        """Authenticate credentials and return a bearer token payload."""
        if not username or not password:
            raise ValueError("Username and password are required")
        dept = normalize_project_code(department_code)

        if self._backend:
            try:
                result = self._backend(
                    "authenticate",
                    username=username,
                    password=password,
                    department_code=dept,
                )
                return result
            except AuthenticationError:
                raise
            except (ConnectionError, TimeoutError, RuntimeError) as exc:
                raise UpstreamHypervisorError(
                    f"Identity provider error: {exc}"
                ) from exc

        creds = self.DEFAULT_USERS.get(username)
        if not creds or creds[0] != password:
            raise AuthenticationError("Invalid username or password")

        token = f"nic-{uuid.uuid4().hex}"
        role = creds[1]
        self._active_tokens[token] = {"username": username, "role": role, "department_code": dept}
        return {
            "access_token": token,
            "token_type": "Bearer",
            "expires_in": 3600,
            "role": role,
        }

    def validate_token(self, token: str) -> dict:
        """Validate a bearer token and return associated identity metadata."""
        if token not in self._active_tokens:
            raise AuthenticationError("Invalid or expired access token")
        return self._active_tokens[token]


# ═══════════════════════════════════════════════════════════════════════════
#  Quota Manager
# ═══════════════════════════════════════════════════════════════════════════

class QuotaManager:
    """Checks vCPU, RAM-GB, and Storage-GB limits per government department."""

    DEFAULT_LIMITS = {
        "vcpu": 128,
        "ram_gb": 512,
        "storage_gb": 10240,
    }

    def __init__(self, backend=None):
        self._backend = backend  # e.g. a DB or API client
        self._usage = {}  # dept_code -> {vcpu, ram_gb, storage_gb}

    def get_usage(self, department_code: str) -> dict:
        """Return current usage for a department."""
        dept = normalize_project_code(department_code)
        if self._backend:
            try:
                remote = self._backend("get_usage", department_code=dept)
                if isinstance(remote, dict):
                    return remote
            except (ConnectionError, TimeoutError, RuntimeError) as exc:
                raise UpstreamHypervisorError(f"Quota backend error: {exc}") from exc
        return dict(self._usage.get(dept, {"vcpu": 0, "ram_gb": 0, "storage_gb": 0}))

    def check_quota(self, department_code: str, requested: dict) -> dict:
        """Check whether the requested resources fit within department limits.

        Returns:
            Dict with new totals and 'within_limits' flag.
        Raises:
            ValueError on bad input.
        """
        dept = normalize_project_code(department_code)
        current = self.get_usage(dept)
        return calculate_resource_quota_usage(current, requested)

    def reserve(self, department_code: str, resources: dict) -> dict:
        """Reserve resources for a department after quota check.

        Raises:
            QuotaExceededError if quota would be exceeded.
        """
        result = self.check_quota(department_code, resources)
        if not result["within_limits"]:
            raise QuotaExceededError(
                f"Quota exceeded for department '{department_code}'"
            )
        dept = normalize_project_code(department_code)
        self._usage[dept] = {
            "vcpu": result["vcpu"],
            "ram_gb": result["ram_gb"],
            "storage_gb": result["storage_gb"],
        }
        return result

    def release(self, department_code: str, resources: dict) -> dict:
        """Release previously reserved resources."""
        dept = normalize_project_code(department_code)
        current = self.get_usage(dept)
        for key in ("vcpu", "ram_gb", "storage_gb"):
            current[key] = max(0, current[key] - resources.get(key, 0))
        self._usage[dept] = current
        return current


# ═══════════════════════════════════════════════════════════════════════════
#  Compute Provisioning Service
# ═══════════════════════════════════════════════════════════════════════════

class ComputeProvisioningService:
    """Create, resize, start/stop, and terminate VM instances."""

    def __init__(self, quota_manager: QuotaManager, backend=None):
        self._quota = quota_manager
        self._backend = backend
        self._vms = {}  # vm_id -> vm_dict

    def _call_backend(self, op: str, **kwargs):
        """Invoke injected hypervisor backend and map transport failures."""
        if self._backend:
            try:
                return self._backend(op, **kwargs)
            except (ConnectionError, TimeoutError, RuntimeError) as exc:
                raise UpstreamHypervisorError(
                    f"Hypervisor failure during '{op}': {exc}"
                ) from exc
        return None

    def create_vm(self, hostname: str, vcpus: int, ram_gb: int,
                  image: str, department_code: str, role: str = "admin") -> dict:
        """Provision a new VM instance."""
        check_rbac_permission(role, "create")
        hostname = validate_vm_hostname(hostname)
        dept = normalize_project_code(department_code)

        if vcpus < 1 or vcpus > 64:
            raise ValueError("vCPUs must be between 1 and 64")
        if ram_gb < 1 or ram_gb > 256:
            raise ValueError("RAM must be between 1 and 256 GB")

        reserved = {"vcpu": vcpus, "ram_gb": ram_gb, "storage_gb": 0}
        self._quota.reserve(dept, reserved)

        try:
            self._call_backend("create_vm", hostname=hostname)
        except UpstreamHypervisorError:
            self._quota.release(dept, reserved)
            raise

        vm_id = f"vm-{uuid.uuid4().hex[:12]}"
        vm = {
            "vm_id": vm_id,
            "hostname": hostname,
            "vcpus": vcpus,
            "ram_gb": ram_gb,
            "image": image,
            "status": "running",
            "department_code": dept,
        }
        self._vms[vm_id] = vm
        return vm

    def get_vm(self, vm_id: str, role: str = "viewer") -> dict:
        """Retrieve VM details."""
        check_rbac_permission(role, "read")
        if vm_id not in self._vms:
            raise KeyError(f"VM '{vm_id}' not found")
        return self._vms[vm_id]

    def resize_vm(self, vm_id: str, vcpus: int, ram_gb: int,
                  role: str = "operator") -> dict:
        """Resize an existing VM (must be stopped)."""
        check_rbac_permission(role, "update")
        vm = self.get_vm(vm_id, role="admin")

        if vm["status"] != "stopped":
            raise RuntimeError("VM must be stopped before resizing")

        if vcpus < 1 or vcpus > 64:
            raise ValueError("vCPUs must be between 1 and 64")
        if ram_gb < 1 or ram_gb > 256:
            raise ValueError("RAM must be between 1 and 256 GB")

        # Release old, reserve new (restore old on failure)
        dept = vm["department_code"]
        old_res = {"vcpu": vm["vcpus"], "ram_gb": vm["ram_gb"], "storage_gb": 0}
        new_res = {"vcpu": vcpus, "ram_gb": ram_gb, "storage_gb": 0}
        self._quota.release(dept, old_res)
        try:
            self._quota.reserve(dept, new_res)
        except QuotaExceededError:
            self._quota.reserve(dept, old_res)
            raise

        try:
            self._call_backend("resize_vm", vm_id=vm_id, vcpus=vcpus, ram_gb=ram_gb)
        except UpstreamHypervisorError:
            self._quota.release(dept, new_res)
            self._quota.reserve(dept, old_res)
            raise

        vm["vcpus"] = vcpus
        vm["ram_gb"] = ram_gb
        return vm

    def action_vm(self, vm_id: str, action: str, role: str = "operator") -> dict:
        """Start, stop, or terminate a VM."""
        check_rbac_permission(role, "update")
        vm = self.get_vm(vm_id, role="admin")
        valid_actions = {"start", "stop", "terminate"}

        if action not in valid_actions:
            raise ValueError(f"Invalid action: '{action}'")

        if action == "start":
            if vm["status"] == "terminated":
                raise RuntimeError("Cannot start a terminated VM")
            self._call_backend("start_vm", vm_id=vm_id)
            vm["status"] = "running"
        elif action == "stop":
            if vm["status"] == "terminated":
                raise RuntimeError("Cannot stop a terminated VM")
            self._call_backend("stop_vm", vm_id=vm_id)
            vm["status"] = "stopped"
        else:  # terminate
            self._call_backend("terminate_vm", vm_id=vm_id)
            vm["status"] = "terminated"
            self._quota.release(
                vm["department_code"],
                {"vcpu": vm["vcpus"], "ram_gb": vm["ram_gb"], "storage_gb": 0},
            )

        return vm

    def list_vms(self, department_code: str = None, role: str = "viewer") -> list:
        """List all VMs, optionally filtered by department."""
        check_rbac_permission(role, "read")
        vms = list(self._vms.values())
        if department_code:
            dept = normalize_project_code(department_code)
            vms = [v for v in vms if v["department_code"] == dept]
        return vms


# ═══════════════════════════════════════════════════════════════════════════
#  Volume Storage Service
# ═══════════════════════════════════════════════════════════════════════════

class VolumeStorageService:
    """Create, attach, detach, and delete block storage volumes."""

    def __init__(self, quota_manager: QuotaManager, backend=None):
        self._quota = quota_manager
        self._backend = backend
        self._volumes = {}

    def _call_backend(self, op: str, **kwargs):
        """Invoke injected storage backend and map transport failures."""
        if self._backend:
            try:
                return self._backend(op, **kwargs)
            except (ConnectionError, TimeoutError, RuntimeError) as exc:
                raise UpstreamHypervisorError(
                    f"Storage backend failure during '{op}': {exc}"
                ) from exc
        return None

    def create_volume(self, name: str, size_gb: int, volume_type: str,
                      department_code: str, role: str = "admin") -> dict:
        """Create a new block storage volume."""
        check_rbac_permission(role, "create")
        dept = normalize_project_code(department_code)

        if size_gb < 1 or size_gb > 16384:
            raise ValueError("Volume size must be between 1 and 16384 GB")
        if volume_type not in ("ssd", "hdd"):
            raise ValueError("volume_type must be 'ssd' or 'hdd'")

        reserved = {"vcpu": 0, "ram_gb": 0, "storage_gb": size_gb}
        self._quota.reserve(dept, reserved)

        try:
            self._call_backend("create_volume", name=name, size_gb=size_gb)
        except UpstreamHypervisorError:
            self._quota.release(dept, reserved)
            raise

        vol_id = f"vol-{uuid.uuid4().hex[:12]}"
        vol = {
            "volume_id": vol_id,
            "name": name,
            "size_gb": size_gb,
            "volume_type": volume_type,
            "status": "available",
            "attached_to": None,
            "department_code": dept,
        }
        self._volumes[vol_id] = vol
        return vol

    def get_volume(self, volume_id: str, role: str = "viewer") -> dict:
        """Retrieve volume details."""
        check_rbac_permission(role, "read")
        if volume_id not in self._volumes:
            raise KeyError(f"Volume '{volume_id}' not found")
        return self._volumes[volume_id]

    def attach_volume(self, volume_id: str, vm_id: str,
                      role: str = "operator") -> dict:
        """Attach a volume to a VM."""
        check_rbac_permission(role, "update")
        vol = self.get_volume(volume_id, role="admin")

        if vol["status"] != "available":
            raise RuntimeError(
                f"Volume '{volume_id}' is not available (status: {vol['status']})"
            )

        self._call_backend("attach_volume", volume_id=volume_id, vm_id=vm_id)
        vol["status"] = "in-use"
        vol["attached_to"] = vm_id
        return vol

    def detach_volume(self, volume_id: str, role: str = "operator") -> dict:
        """Detach a volume from its VM."""
        check_rbac_permission(role, "update")
        vol = self.get_volume(volume_id, role="admin")

        if vol["status"] != "in-use":
            raise RuntimeError(
                f"Volume '{volume_id}' is not attached (status: {vol['status']})"
            )

        self._call_backend("detach_volume", volume_id=volume_id)
        vol["status"] = "available"
        vol["attached_to"] = None
        return vol

    def delete_volume(self, volume_id: str, department_code: str,
                      role: str = "admin") -> dict:
        """Delete a volume (must be detached first)."""
        check_rbac_permission(role, "delete")
        vol = self.get_volume(volume_id, role="admin")

        if vol["status"] == "in-use":
            raise RuntimeError("Cannot delete an attached volume; detach first")

        self._call_backend("delete_volume", volume_id=volume_id)
        self._quota.release(
            department_code,
            {"vcpu": 0, "ram_gb": 0, "storage_gb": vol["size_gb"]},
        )
        vol["status"] = "deleted"
        return vol

    def list_volumes(self, department_code: str = None,
                     role: str = "viewer") -> list:
        """List all volumes, optionally filtered by department."""
        check_rbac_permission(role, "read")
        vols = list(self._volumes.values())
        if department_code:
            dept = normalize_project_code(department_code)
            vols = [v for v in vols if v["department_code"] == dept]
        return vols


# ═══════════════════════════════════════════════════════════════════════════
#  Network Security Service
# ═══════════════════════════════════════════════════════════════════════════

class NetworkSecurityService:
    """Add and remove ingress/egress firewall rules."""

    def __init__(self, backend=None):
        self._backend = backend
        self._rules = {}

    def _call_backend(self, op: str, **kwargs):
        """Invoke injected SDN/firewall backend and map transport failures."""
        if self._backend:
            try:
                return self._backend(op, **kwargs)
            except (ConnectionError, TimeoutError, RuntimeError) as exc:
                raise UpstreamHypervisorError(
                    f"Network controller failure during '{op}': {exc}"
                ) from exc
        return None

    def add_rule(self, direction: str, protocol: str, port_range: str,
                 cidr_block: str, action: str, department_code: str,
                 role: str = "admin") -> dict:
        """Add a firewall rule."""
        check_rbac_permission(role, "create")
        validate_cidr_block(cidr_block)
        dept = normalize_project_code(department_code)

        if direction not in ("ingress", "egress"):
            raise ValueError("direction must be 'ingress' or 'egress'")
        if protocol not in ("tcp", "udp", "icmp"):
            raise ValueError("protocol must be 'tcp', 'udp', or 'icmp'")
        if action not in ("allow", "deny"):
            raise ValueError("action must be 'allow' or 'deny'")

        self._call_backend(
            "add_rule",
            direction=direction,
            protocol=protocol,
            port_range=port_range,
            cidr_block=cidr_block,
            action=action,
        )

        rule_id = f"rule-{uuid.uuid4().hex[:12]}"
        rule = {
            "rule_id": rule_id,
            "direction": direction,
            "protocol": protocol,
            "port_range": port_range,
            "cidr_block": cidr_block,
            "action": action,
            "department_code": dept,
        }
        self._rules[rule_id] = rule
        return rule

    def remove_rule(self, rule_id: str, role: str = "admin") -> dict:
        """Remove a firewall rule."""
        check_rbac_permission(role, "delete")
        if rule_id not in self._rules:
            raise KeyError(f"Firewall rule '{rule_id}' not found")

        self._call_backend("remove_rule", rule_id=rule_id)
        rule = self._rules.pop(rule_id)
        return rule

    def list_rules(self, department_code: str = None,
                   role: str = "viewer") -> list:
        """List all firewall rules, optionally filtered by department."""
        check_rbac_permission(role, "read")
        rules = list(self._rules.values())
        if department_code:
            dept = normalize_project_code(department_code)
            rules = [r for r in rules if r["department_code"] == dept]
        return rules

# Dead code blocks (_legacy_billing_estimator, _strict_validate_with_fallback,
# _deprecated_route_prefix_builder) were REMOVED after coverage audit.
# See docs/DEAD_CODE_AUDIT.md for details.
