"""
Flask-RESTX API Models (Request / Response Schemas)
====================================================
Defines the Swagger / OpenAPI request and response models for the
Cloud Self-Service Portal resources.
"""

from flask_restx import fields


def register_models(api):
    """Register all API models with the given Api instance and return them."""

    # ── Auth Token Models ───────────────────────────────────────────────
    auth_token_request = api.model("AuthTokenRequest", {
        "username": fields.String(required=True, description="Government portal username"),
        "password": fields.String(required=True, description="Account password"),
        "department_code": fields.String(required=True, description="Department project code"),
    })

    auth_token_response = api.model("AuthTokenResponse", {
        "access_token": fields.String(description="JWT access token"),
        "token_type": fields.String(description="Bearer"),
        "expires_in": fields.Integer(description="Token lifetime in seconds"),
        "role": fields.String(description="User RBAC role"),
    })

    # ── Virtual Machine (Compute) Models ────────────────────────────────
    vm_request = api.model("VMRequest", {
        "hostname": fields.String(required=True, description="VM hostname (3-63 chars, alphanumeric + hyphens)"),
        "vcpus": fields.Integer(required=True, description="Number of vCPUs (1-64)"),
        "ram_gb": fields.Integer(required=True, description="RAM in GB (1-256)"),
        "image": fields.String(required=True, description="OS image name"),
        "department_code": fields.String(required=True, description="Owning department code"),
    })

    vm_response = api.model("VMResponse", {
        "vm_id": fields.String(description="Unique VM identifier"),
        "hostname": fields.String(description="VM hostname"),
        "vcpus": fields.Integer(description="Allocated vCPUs"),
        "ram_gb": fields.Integer(description="Allocated RAM in GB"),
        "image": fields.String(description="OS image"),
        "status": fields.String(description="VM status (running/stopped/terminated)"),
        "department_code": fields.String(description="Owning department"),
    })

    vm_resize_request = api.model("VMResizeRequest", {
        "vcpus": fields.Integer(required=True, description="New vCPU count"),
        "ram_gb": fields.Integer(required=True, description="New RAM in GB"),
    })

    vm_action_request = api.model("VMActionRequest", {
        "action": fields.String(required=True, description="Action: start | stop | terminate"),
    })

    # ── Block Storage Volume Models ─────────────────────────────────────
    volume_request = api.model("VolumeRequest", {
        "name": fields.String(required=True, description="Volume name"),
        "size_gb": fields.Integer(required=True, description="Volume size in GB (1-16384)"),
        "volume_type": fields.String(required=True, description="Type: ssd | hdd"),
        "department_code": fields.String(required=True, description="Owning department"),
    })

    volume_response = api.model("VolumeResponse", {
        "volume_id": fields.String(description="Unique volume identifier"),
        "name": fields.String(description="Volume name"),
        "size_gb": fields.Integer(description="Size in GB"),
        "volume_type": fields.String(description="ssd or hdd"),
        "status": fields.String(description="available / in-use / deleted"),
        "attached_to": fields.String(description="VM ID if attached"),
        "department_code": fields.String(description="Owning department"),
    })

    volume_attach_request = api.model("VolumeAttachRequest", {
        "vm_id": fields.String(required=True, description="VM to attach to"),
    })

    # ── Firewall / Security Rule Models ─────────────────────────────────
    firewall_rule_request = api.model("FirewallRuleRequest", {
        "direction": fields.String(required=True, description="ingress | egress"),
        "protocol": fields.String(required=True, description="tcp | udp | icmp"),
        "port_range": fields.String(required=True, description="Port or range, e.g. '443' or '8000-8080'"),
        "cidr_block": fields.String(required=True, description="CIDR notation, e.g. '10.0.0.0/8'"),
        "action": fields.String(required=True, description="allow | deny"),
        "department_code": fields.String(required=True, description="Owning department"),
    })

    firewall_rule_response = api.model("FirewallRuleResponse", {
        "rule_id": fields.String(description="Unique rule identifier"),
        "direction": fields.String(description="ingress or egress"),
        "protocol": fields.String(description="Protocol"),
        "port_range": fields.String(description="Port range"),
        "cidr_block": fields.String(description="CIDR block"),
        "action": fields.String(description="allow or deny"),
        "department_code": fields.String(description="Department"),
    })

    # ── Quota Models ────────────────────────────────────────────────────
    quota_response = api.model("QuotaResponse", {
        "department_code": fields.String(description="Department code"),
        "vcpu_used": fields.Integer(description="vCPUs currently used"),
        "vcpu_limit": fields.Integer(description="vCPU limit"),
        "ram_gb_used": fields.Integer(description="RAM GB used"),
        "ram_gb_limit": fields.Integer(description="RAM GB limit"),
        "storage_gb_used": fields.Integer(description="Storage GB used"),
        "storage_gb_limit": fields.Integer(description="Storage GB limit"),
    })

    return {
        "auth_token_request": auth_token_request,
        "auth_token_response": auth_token_response,
        "vm_request": vm_request,
        "vm_response": vm_response,
        "vm_resize_request": vm_resize_request,
        "vm_action_request": vm_action_request,
        "volume_request": volume_request,
        "volume_response": volume_response,
        "volume_attach_request": volume_attach_request,
        "firewall_rule_request": firewall_rule_request,
        "firewall_rule_response": firewall_rule_response,
        "quota_response": quota_response,
    }
