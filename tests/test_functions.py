"""
Function-Level Tests (Category 3)
====================================
Parametrized tests for every standalone pure function in app/validators.py.

Problem Statement Category: Function-Level Testing
"""

import pytest
from app.validators import (
    validate_vm_hostname,
    validate_cidr_block,
    calculate_resource_quota_usage,
    check_rbac_permission,
    normalize_project_code,
)


# ═══════════════════════════════════════════════════════════════════════════
#  validate_vm_hostname
# ═══════════════════════════════════════════════════════════════════════════

class TestValidateVMHostname:
    """Parametrized tests for validate_vm_hostname()."""

    @pytest.mark.parametrize("hostname,expected", [
        ("web-server-01", "web-server-01"),
        ("db-01", "db-01"),
        ("my-long-hostname-for-testing", "my-long-hostname-for-testing"),
        ("ABC-DEF-123", "abc-def-123"),  # case normalization
        ("  web-host  ", "web-host"),    # whitespace stripping
        ("a" * 63, "a" * 63),           # max length boundary
        ("abc", "abc"),                  # min length boundary
    ])
    def test_valid_hostnames(self, hostname, expected):
        """Valid hostnames are normalized and returned."""
        assert validate_vm_hostname(hostname) == expected

    @pytest.mark.parametrize("hostname,error_match", [
        ("ab", "3-63 characters"),                        # too short
        ("a" * 64, "3-63 characters"),                    # too long
        ("-invalid", "start/end with alphanumeric"),       # starts with hyphen
        ("invalid-", "start/end with alphanumeric"),       # ends with hyphen
        ("no--double", "consecutive hyphens"),             # consecutive hyphens
        ("bad hostname", "start/end with alphanumeric"),   # space in middle
        ("under_score", "start/end with alphanumeric"),    # underscore
        ("special!char", "start/end with alphanumeric"),   # special chars
    ])
    def test_invalid_hostnames(self, hostname, error_match):
        """Invalid hostnames raise ValueError with descriptive message."""
        with pytest.raises(ValueError, match=error_match):
            validate_vm_hostname(hostname)

    def test_non_string_hostname_raises(self):
        """Non-string input raises ValueError."""
        with pytest.raises(ValueError, match="must be a string"):
            validate_vm_hostname(12345)

    def test_none_hostname_raises(self):
        """None input raises ValueError."""
        with pytest.raises(ValueError, match="must be a string"):
            validate_vm_hostname(None)


# ═══════════════════════════════════════════════════════════════════════════
#  validate_cidr_block
# ═══════════════════════════════════════════════════════════════════════════

class TestValidateCIDRBlock:
    """Parametrized tests for validate_cidr_block()."""

    @pytest.mark.parametrize("cidr", [
        "10.0.0.0/8",
        "192.168.1.0/24",
        "172.16.0.0/12",
        "0.0.0.0/0",
        "255.255.255.255/32",
        "  10.0.0.0/8  ",  # whitespace
    ])
    def test_valid_cidrs(self, cidr):
        """Valid CIDR blocks return True."""
        assert validate_cidr_block(cidr) is True

    @pytest.mark.parametrize("cidr,error_match", [
        ("not-a-cidr", "Invalid CIDR format"),
        ("10.0.0/8", "Invalid CIDR format"),
        ("10.0.0.0", "Invalid CIDR format"),
        ("10.0.0.0/", "Invalid CIDR format"),
        ("10.0.0.0/33", "Invalid prefix length"),
        ("256.0.0.0/8", "Invalid octet"),
        ("10.0.0.999/24", "Invalid octet"),
        ("10.0.0.0/-1", "Invalid CIDR format"),
        ("", "Invalid CIDR format"),
    ])
    def test_invalid_cidrs(self, cidr, error_match):
        """Invalid CIDRs raise ValueError with descriptive message."""
        with pytest.raises(ValueError, match=error_match):
            validate_cidr_block(cidr)

    def test_non_string_cidr_raises(self):
        """Non-string input raises ValueError."""
        with pytest.raises(ValueError, match="must be a string"):
            validate_cidr_block(12345)


# ═══════════════════════════════════════════════════════════════════════════
#  calculate_resource_quota_usage
# ═══════════════════════════════════════════════════════════════════════════

class TestCalculateResourceQuotaUsage:
    """Parametrized tests for calculate_resource_quota_usage()."""

    @pytest.mark.parametrize("current,requested,within", [
        ({"vcpu": 0, "ram_gb": 0, "storage_gb": 0}, {"vcpu": 4, "ram_gb": 8, "storage_gb": 100}, True),
        ({"vcpu": 120, "ram_gb": 500, "storage_gb": 10000}, {"vcpu": 8, "ram_gb": 12, "storage_gb": 240}, True),
        ({"vcpu": 127, "ram_gb": 511, "storage_gb": 10239}, {"vcpu": 1, "ram_gb": 1, "storage_gb": 1}, True),  # exactly at limit
    ])
    def test_within_limits(self, current, requested, within):
        """Resources within limits have within_limits=True."""
        result = calculate_resource_quota_usage(current, requested)
        assert result["within_limits"] is within

    @pytest.mark.parametrize("current,requested", [
        ({"vcpu": 127, "ram_gb": 0, "storage_gb": 0}, {"vcpu": 2, "ram_gb": 0, "storage_gb": 0}),
        ({"vcpu": 0, "ram_gb": 510, "storage_gb": 0}, {"vcpu": 0, "ram_gb": 3, "storage_gb": 0}),
        ({"vcpu": 0, "ram_gb": 0, "storage_gb": 10240}, {"vcpu": 0, "ram_gb": 0, "storage_gb": 1}),
    ])
    def test_exceeds_limits(self, current, requested):
        """Resources exceeding limits have within_limits=False."""
        result = calculate_resource_quota_usage(current, requested)
        assert result["within_limits"] is False

    def test_totals_are_correct(self):
        """Result totals equal current + requested."""
        result = calculate_resource_quota_usage(
            {"vcpu": 10, "ram_gb": 20, "storage_gb": 500},
            {"vcpu": 5, "ram_gb": 10, "storage_gb": 200},
        )
        assert result["vcpu"] == 15
        assert result["ram_gb"] == 30
        assert result["storage_gb"] == 700

    def test_missing_keys_raises(self):
        """Missing keys in input raises ValueError."""
        with pytest.raises(ValueError, match="Missing keys"):
            calculate_resource_quota_usage({"vcpu": 0}, {"vcpu": 0, "ram_gb": 0, "storage_gb": 0})

    def test_negative_values_raises(self):
        """Negative values raise ValueError."""
        with pytest.raises(ValueError, match="non-negative"):
            calculate_resource_quota_usage(
                {"vcpu": -1, "ram_gb": 0, "storage_gb": 0},
                {"vcpu": 0, "ram_gb": 0, "storage_gb": 0},
            )

    def test_non_dict_current_raises(self):
        """Non-dict input raises ValueError."""
        with pytest.raises(ValueError, match="must be a dictionary"):
            calculate_resource_quota_usage("not a dict", {"vcpu": 0, "ram_gb": 0, "storage_gb": 0})

    def test_non_dict_requested_raises(self):
        """Non-dict requested raises ValueError."""
        with pytest.raises(ValueError, match="must be a dictionary"):
            calculate_resource_quota_usage({"vcpu": 0, "ram_gb": 0, "storage_gb": 0}, None)

    def test_zero_requested(self):
        """Zero requested returns current as-is with within_limits=True."""
        result = calculate_resource_quota_usage(
            {"vcpu": 10, "ram_gb": 20, "storage_gb": 500},
            {"vcpu": 0, "ram_gb": 0, "storage_gb": 0},
        )
        assert result["vcpu"] == 10
        assert result["within_limits"] is True


# ═══════════════════════════════════════════════════════════════════════════
#  check_rbac_permission
# ═══════════════════════════════════════════════════════════════════════════

class TestCheckRBACPermission:
    """Parametrized tests for check_rbac_permission()."""

    @pytest.mark.parametrize("role,action", [
        ("admin", "create"),
        ("admin", "read"),
        ("admin", "update"),
        ("admin", "delete"),
        ("admin", "audit"),
        ("operator", "create"),
        ("operator", "read"),
        ("operator", "update"),
        ("viewer", "read"),
        ("auditor", "read"),
        ("auditor", "audit"),
    ])
    def test_allowed_permissions(self, role, action):
        """Role-action pairs that are allowed return True."""
        assert check_rbac_permission(role, action) is True

    @pytest.mark.parametrize("role,action", [
        ("ADMIN", "CREATE"),  # case insensitivity
        ("  admin  ", "  read  "),  # whitespace
        ("Admin", "Read"),  # mixed case
    ])
    def test_case_insensitive_permissions(self, role, action):
        """Permissions are case-insensitive."""
        assert check_rbac_permission(role, action) is True

    @pytest.mark.parametrize("role,action", [
        ("viewer", "create"),
        ("viewer", "update"),
        ("viewer", "delete"),
        ("viewer", "audit"),
        ("operator", "delete"),
        ("operator", "audit"),
        ("auditor", "create"),
        ("auditor", "update"),
        ("auditor", "delete"),
    ])
    def test_denied_permissions(self, role, action):
        """Role-action pairs that are denied raise PermissionError."""
        with pytest.raises(PermissionError, match="does not have"):
            check_rbac_permission(role, action)

    def test_unknown_role_raises(self):
        """Unknown role raises ValueError."""
        with pytest.raises(ValueError, match="Unknown role"):
            check_rbac_permission("superuser", "read")

    def test_unknown_action_raises(self):
        """Unknown action raises ValueError."""
        with pytest.raises(ValueError, match="Unknown action"):
            check_rbac_permission("admin", "execute")

    def test_non_string_role_raises(self):
        """Non-string role raises ValueError."""
        with pytest.raises(ValueError, match="must be strings"):
            check_rbac_permission(123, "read")

    def test_non_string_action_raises(self):
        """Non-string action raises ValueError."""
        with pytest.raises(ValueError, match="must be strings"):
            check_rbac_permission("admin", None)


# ═══════════════════════════════════════════════════════════════════════════
#  normalize_project_code
# ═══════════════════════════════════════════════════════════════════════════

class TestNormalizeProjectCode:
    """Parametrized tests for normalize_project_code()."""

    @pytest.mark.parametrize("code,expected", [
        ("IT-001", "IT-001"),
        ("mod-12345", "MOD-12345"),       # lowercase to uppercase
        ("  IT-001  ", "IT-001"),          # whitespace stripping
        ("it-001", "IT-001"),             # all lowercase
        ("ADMIN-99999999", "ADMIN-99999999"),  # max digits
        ("AB-123", "AB-123"),             # min alpha + min digits
        ("ABCDE-12345678", "ABCDE-12345678"),  # max alpha + max digits
    ])
    def test_valid_project_codes(self, code, expected):
        """Valid project codes are normalized."""
        assert normalize_project_code(code) == expected

    @pytest.mark.parametrize("code,error_match", [
        ("", "Invalid project code"),
        ("TOOLONG6-001", "Invalid project code"),    # 6 alpha chars
        ("A-001", "Invalid project code"),            # 1 alpha char
        ("IT-01", "Invalid project code"),            # 2 digits
        ("IT-123456789", "Invalid project code"),     # 9 digits
        ("IT001", "Invalid project code"),            # no hyphen
        ("IT--001", "Invalid project code"),          # double hyphen
        ("123-456", "Invalid project code"),          # digits as prefix
        ("-IT-001", "Invalid project code"),          # leading hyphen
        ("IT-001-X", "Invalid project code"),         # extra suffix
    ])
    def test_invalid_project_codes(self, code, error_match):
        """Invalid project codes raise ValueError."""
        with pytest.raises(ValueError, match=error_match):
            normalize_project_code(code)

    def test_non_string_code_raises(self):
        """Non-string input raises ValueError."""
        with pytest.raises(ValueError, match="must be a string"):
            normalize_project_code(12345)

    def test_none_code_raises(self):
        """None input raises ValueError."""
        with pytest.raises(ValueError, match="must be a string"):
            normalize_project_code(None)
