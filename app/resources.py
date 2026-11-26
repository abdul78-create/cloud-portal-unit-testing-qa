"""
Flask-RESTX Resource Classes
==============================
HTTP endpoint handlers wired to service classes and API models.
"""

from functools import wraps
from flask import current_app, request
from flask_restx import Namespace, Resource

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

# ── Shared service singletons (created on import; mockable in unit tests) ──
_auth_svc = AuthTokenService()
_quota_mgr = QuotaManager()
_compute_svc = ComputeProvisioningService(_quota_mgr)
_volume_svc = VolumeStorageService(_quota_mgr)
_network_svc = NetworkSecurityService()

# ── Namespaces ──────────────────────────────────────────────────────────
auth_ns = Namespace("auth", description="Authentication Token operations")
compute_ns = Namespace("compute", description="Virtual Machine operations")
storage_ns = Namespace("storage", description="Block Storage Volume operations")
network_ns = Namespace("network", description="Firewall / Security Rule operations")
quota_ns = Namespace("quota", description="Resource Quota operations")

# Ordered from most specific exception subclass to broadest base exception.
_ERROR_STATUS_MAP = (
    (AuthenticationError, 401),
    (QuotaExceededError, 409),
    (PermissionError, 403),
    (KeyError, 404),
    (ValueError, 400),
    (UpstreamHypervisorError, 502),
    (RuntimeError, 409),
)


def _handle_api_errors(fn):
    """Map domain/service exceptions uniformly to JSON HTTP responses."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except Exception as exc:
            for exc_type, status_code in _ERROR_STATUS_MAP:
                if isinstance(exc, exc_type):
                    return {"error": str(exc)}, status_code
            raise  # pragma: no cover

    return wrapper


def _get_role() -> str:
    """Resolve user role from Bearer token or X-Role header.

    If an Authorization header is supplied, validates the Bearer token via
    _auth_svc and raises AuthenticationError (HTTP 401) if invalid.
    Otherwise falls back to X-Role (default 'viewer').
    """
    auth_header = request.headers.get("Authorization")
    if auth_header is not None:
        if not auth_header.startswith("Bearer "):
            raise AuthenticationError("Authorization header must use Bearer scheme")
        token = auth_header.split(" ", 1)[1].strip()
        identity = _auth_svc.validate_token(token)
        return identity["role"]
    return request.headers.get("X-Role", "viewer").strip().lower()


def _get_model(name: str):
    """Look up registered Swagger model if running inside an app context."""
    return current_app.extensions.get("api_models", {}).get(name)


# ═══════════════════════════════════════════════════════════════════════════
#  Auth Resources
# ═══════════════════════════════════════════════════════════════════════════

@auth_ns.route("/token")
class AuthTokenResource(Resource):
    """Issue authentication tokens for portal access."""

    @_handle_api_errors
    def post(self):
        """Authenticate portal user and return a Bearer token."""
        _ = _get_model("auth_token_request")
        data = request.get_json(force=True)
        token_data = _auth_svc.issue_token(
            username=data.get("username", ""),
            password=data.get("password", ""),
            department_code=data.get("department_code", ""),
        )
        return token_data, 200


# ═══════════════════════════════════════════════════════════════════════════
#  Compute Resources
# ═══════════════════════════════════════════════════════════════════════════

@compute_ns.route("/vms")
class VMListResource(Resource):
    """List and create virtual machines."""

    @_handle_api_errors
    def get(self):
        """List all VMs."""
        dept = request.args.get("department_code")
        vms = _compute_svc.list_vms(department_code=dept, role=_get_role())
        return vms, 200

    @_handle_api_errors
    def post(self):
        """Create a new VM."""
        _ = _get_model("vm_request")
        data = request.get_json(force=True)
        vm = _compute_svc.create_vm(
            hostname=data.get("hostname", ""),
            vcpus=data.get("vcpus", 0),
            ram_gb=data.get("ram_gb", 0),
            image=data.get("image", ""),
            department_code=data.get("department_code", ""),
            role=_get_role(),
        )
        return vm, 201


@compute_ns.route("/vms/<string:vm_id>")
class VMResource(Resource):
    """Get, resize, or terminate a single VM."""

    @_handle_api_errors
    def get(self, vm_id):
        """Get VM details."""
        vm = _compute_svc.get_vm(vm_id, role=_get_role())
        return vm, 200

    @_handle_api_errors
    def put(self, vm_id):
        """Resize a VM."""
        _ = _get_model("vm_resize_request")
        data = request.get_json(force=True)
        vm = _compute_svc.resize_vm(
            vm_id=vm_id,
            vcpus=data.get("vcpus", 0),
            ram_gb=data.get("ram_gb", 0),
            role=_get_role(),
        )
        return vm, 200

    @_handle_api_errors
    def delete(self, vm_id):
        """Terminate a VM."""
        vm = _compute_svc.action_vm(vm_id, "terminate", role=_get_role())
        return vm, 200


@compute_ns.route("/vms/<string:vm_id>/action")
class VMActionResource(Resource):
    """Perform actions (start/stop/terminate) on a VM."""

    @_handle_api_errors
    def post(self, vm_id):
        """Execute a VM action."""
        _ = _get_model("vm_action_request")
        data = request.get_json(force=True)
        vm = _compute_svc.action_vm(
            vm_id=vm_id,
            action=data.get("action", ""),
            role=_get_role(),
        )
        return vm, 200


# ═══════════════════════════════════════════════════════════════════════════
#  Storage Resources
# ═══════════════════════════════════════════════════════════════════════════

@storage_ns.route("/volumes")
class VolumeListResource(Resource):
    """List and create block storage volumes."""

    @_handle_api_errors
    def get(self):
        """List all volumes."""
        dept = request.args.get("department_code")
        vols = _volume_svc.list_volumes(department_code=dept, role=_get_role())
        return vols, 200

    @_handle_api_errors
    def post(self):
        """Create a new volume."""
        _ = _get_model("volume_request")
        data = request.get_json(force=True)
        vol = _volume_svc.create_volume(
            name=data.get("name", ""),
            size_gb=data.get("size_gb", 0),
            volume_type=data.get("volume_type", ""),
            department_code=data.get("department_code", ""),
            role=_get_role(),
        )
        return vol, 201


@storage_ns.route("/volumes/<string:volume_id>")
class VolumeResource(Resource):
    """Get or delete a volume."""

    @_handle_api_errors
    def get(self, volume_id):
        """Get volume details."""
        vol = _volume_svc.get_volume(volume_id, role=_get_role())
        return vol, 200

    @_handle_api_errors
    def delete(self, volume_id):
        """Delete a volume."""
        data = request.get_json(force=True)
        vol = _volume_svc.delete_volume(
            volume_id=volume_id,
            department_code=data.get("department_code", ""),
            role=_get_role(),
        )
        return vol, 200


@storage_ns.route("/volumes/<string:volume_id>/attach")
class VolumeAttachResource(Resource):
    """Attach a volume to a VM."""

    @_handle_api_errors
    def post(self, volume_id):
        """Attach volume."""
        _ = _get_model("volume_attach_request")
        data = request.get_json(force=True)
        vol = _volume_svc.attach_volume(
            volume_id=volume_id,
            vm_id=data.get("vm_id", ""),
            role=_get_role(),
        )
        return vol, 200


@storage_ns.route("/volumes/<string:volume_id>/detach")
class VolumeDetachResource(Resource):
    """Detach a volume from a VM."""

    @_handle_api_errors
    def post(self, volume_id):
        """Detach volume."""
        vol = _volume_svc.detach_volume(
            volume_id=volume_id,
            role=_get_role(),
        )
        return vol, 200


# ═══════════════════════════════════════════════════════════════════════════
#  Network Security Resources
# ═══════════════════════════════════════════════════════════════════════════

@network_ns.route("/rules")
class FirewallRuleListResource(Resource):
    """List and create firewall rules."""

    @_handle_api_errors
    def get(self):
        """List all firewall rules."""
        dept = request.args.get("department_code")
        rules = _network_svc.list_rules(department_code=dept, role=_get_role())
        return rules, 200

    @_handle_api_errors
    def post(self):
        """Create a new firewall rule."""
        _ = _get_model("firewall_rule_request")
        data = request.get_json(force=True)
        rule = _network_svc.add_rule(
            direction=data.get("direction", ""),
            protocol=data.get("protocol", ""),
            port_range=data.get("port_range", ""),
            cidr_block=data.get("cidr_block", ""),
            action=data.get("action", ""),
            department_code=data.get("department_code", ""),
            role=_get_role(),
        )
        return rule, 201


@network_ns.route("/rules/<string:rule_id>")
class FirewallRuleResource(Resource):
    """Delete a firewall rule."""

    @_handle_api_errors
    def delete(self, rule_id):
        """Remove a firewall rule."""
        rule = _network_svc.remove_rule(rule_id, role=_get_role())
        return rule, 200


# ═══════════════════════════════════════════════════════════════════════════
#  Quota Resources
# ═══════════════════════════════════════════════════════════════════════════

@quota_ns.route("/<string:department_code>")
class QuotaResource(Resource):
    """View quota usage for a department."""

    @_handle_api_errors
    def get(self, department_code):
        """Get current quota usage."""
        _ = _get_model("quota_response")
        _ = _get_role()
        usage = _quota_mgr.get_usage(department_code)
        limits = QuotaManager.DEFAULT_LIMITS
        return {
            "department_code": department_code,
            "vcpu_used": usage["vcpu"],
            "vcpu_limit": limits["vcpu"],
            "ram_gb_used": usage["ram_gb"],
            "ram_gb_limit": limits["ram_gb"],
            "storage_gb_used": usage["storage_gb"],
            "storage_gb_limit": limits["storage_gb"],
        }, 200
