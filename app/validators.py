"""
Standalone Pure Validation Functions
=====================================
Pure functions for input validation, RBAC checks, and resource calculations
used across the Cloud Self-Service Portal.
"""

import re


def validate_vm_hostname(hostname: str) -> str:
    """Validate and normalize a VM hostname.

    Rules:
    - 3–63 characters long
    - Only lowercase alphanumeric characters and hyphens
    - Must start and end with an alphanumeric character
    - No consecutive hyphens

    Returns:
        Normalized (lowercased, stripped) hostname.
    Raises:
        ValueError: If the hostname is invalid.
    """
    if not isinstance(hostname, str):
        raise ValueError("Hostname must be a string")

    hostname = hostname.strip().lower()

    if len(hostname) < 3 or len(hostname) > 63:
        raise ValueError(
            f"Hostname must be 3-63 characters, got {len(hostname)}"
        )

    if not re.match(r"^[a-z0-9][a-z0-9\-]*[a-z0-9]$", hostname):
        raise ValueError(
            "Hostname must start/end with alphanumeric and contain only "
            "lowercase alphanumeric characters and hyphens"
        )

    if "--" in hostname:
        raise ValueError("Hostname must not contain consecutive hyphens")

    return hostname


def validate_cidr_block(cidr: str) -> bool:
    """Validate a CIDR block notation string.

    Args:
        cidr: A string like '10.0.0.0/8' or '192.168.1.0/24'.

    Returns:
        True if the CIDR block is valid.
    Raises:
        ValueError: If the CIDR is malformed.
    """
    if not isinstance(cidr, str):
        raise ValueError("CIDR block must be a string")

    cidr = cidr.strip()
    pattern = r"^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})/(\d{1,2})$"
    match = re.match(pattern, cidr)

    if not match:
        raise ValueError(f"Invalid CIDR format: '{cidr}'")

    octets = [int(match.group(i)) for i in range(1, 5)]
    prefix_len = int(match.group(5))

    for octet in octets:
        if octet < 0 or octet > 255:
            raise ValueError(f"Invalid octet value in CIDR: {octet}")

    if prefix_len < 0 or prefix_len > 32:
        raise ValueError(f"Invalid prefix length: /{prefix_len}")

    return True


def calculate_resource_quota_usage(current: dict, requested: dict) -> dict:
    """Calculate the resulting resource usage after a request.

    Args:
        current: Dict with keys 'vcpu', 'ram_gb', 'storage_gb' (current usage).
        requested: Dict with same keys (additional resources requested).

    Returns:
        Dict with 'vcpu', 'ram_gb', 'storage_gb' as the new totals and
        a 'within_limits' boolean.
    Raises:
        ValueError: If required keys are missing or values are negative.
    """
    required_keys = {"vcpu", "ram_gb", "storage_gb"}

    for label, d in [("current", current), ("requested", requested)]:
        if not isinstance(d, dict):
            raise ValueError(f"'{label}' must be a dictionary")
        missing = required_keys - set(d.keys())
        if missing:
            raise ValueError(f"Missing keys in '{label}': {missing}")
        for key in required_keys:
            if not isinstance(d[key], (int, float)) or d[key] < 0:
                raise ValueError(
                    f"'{label}.{key}' must be a non-negative number"
                )

    # Default limits per government department
    limits = {"vcpu": 128, "ram_gb": 512, "storage_gb": 10240}

    result = {}
    within_limits = True
    for key in required_keys:
        total = current[key] + requested[key]
        result[key] = total
        if total > limits[key]:
            within_limits = False

    result["within_limits"] = within_limits
    return result


def check_rbac_permission(role: str, action: str) -> bool:
    """Check if a role has permission to perform an action.

    Supported roles: 'admin', 'operator', 'viewer', 'auditor'
    Supported actions: 'create', 'read', 'update', 'delete', 'audit'

    Returns:
        True if the role is allowed to perform the action.
    Raises:
        PermissionError: If the role lacks permission.
        ValueError: If the role or action is unknown.
    """
    if not isinstance(role, str) or not isinstance(action, str):
        raise ValueError("Role and action must be strings")

    role = role.strip().lower()
    action = action.strip().lower()

    permissions = {
        "admin": {"create", "read", "update", "delete", "audit"},
        "operator": {"create", "read", "update"},
        "viewer": {"read"},
        "auditor": {"read", "audit"},
    }

    if role not in permissions:
        raise ValueError(f"Unknown role: '{role}'")
    if action not in {"create", "read", "update", "delete", "audit"}:
        raise ValueError(f"Unknown action: '{action}'")

    if action in permissions[role]:
        return True

    raise PermissionError(
        f"Role '{role}' does not have '{action}' permission"
    )


def normalize_project_code(code: str) -> str:
    """Normalize a government department project code.

    Rules:
    - Strip whitespace
    - Convert to uppercase
    - Must match pattern: 2-5 alpha chars, hyphen, 3-8 digits
      (e.g., 'MOD-12345', 'IT-001')

    Returns:
        Normalized project code.
    Raises:
        ValueError: If the code is invalid.
    """
    if not isinstance(code, str):
        raise ValueError("Project code must be a string")

    code = code.strip().upper()

    if not re.match(r"^[A-Z]{2,5}-\d{3,8}$", code):
        raise ValueError(
            f"Invalid project code format: '{code}'. "
            "Expected pattern: 2-5 letters, hyphen, 3-8 digits (e.g., MOD-12345)"
        )

    return code
