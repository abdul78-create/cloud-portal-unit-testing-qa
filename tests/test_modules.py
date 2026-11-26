"""
Module-Level Tests (Category 1)
=================================
Tests for create_app() factory, namespace/route registration,
OpenAPI swagger.json generation, global error handlers, and model registration.

Problem Statement Category: Module-Level Testing
"""

import json
import pytest
from app import create_app
from app.models import register_models


# ── Fixtures ────────────────────────────────────────────────────────────

@pytest.fixture
def app():
    """Create app with testing config."""
    app = create_app({"TESTING": True})
    return app


@pytest.fixture
def client(app):
    """Flask test client."""
    return app.test_client()


# ═══════════════════════════════════════════════════════════════════════════
#  Application Factory Tests
# ═══════════════════════════════════════════════════════════════════════════

class TestAppFactory:
    """Test create_app() configuration and initialization."""

    def test_create_app_returns_flask_instance(self, app):
        """create_app() returns a Flask application."""
        from flask import Flask
        assert isinstance(app, Flask)

    def test_testing_config_applied(self, app):
        """TESTING=True is applied from config dict."""
        assert app.config["TESTING"] is True

    def test_default_config_values(self):
        """Default configuration values are set when no config is passed."""
        app = create_app()
        assert app.config["MAX_VCPU_PER_DEPT"] == 128
        assert app.config["MAX_RAM_GB_PER_DEPT"] == 512
        assert app.config["MAX_STORAGE_GB_PER_DEPT"] == 10240

    def test_custom_config_override(self):
        """Custom config values override defaults."""
        app = create_app({"MAX_VCPU_PER_DEPT": 256})
        assert app.config["MAX_VCPU_PER_DEPT"] == 256

    def test_secret_key_set(self, app):
        """SECRET_KEY is set."""
        assert app.config["SECRET_KEY"] == "cloud-portal-secret"


# ═══════════════════════════════════════════════════════════════════════════
#  Namespace / Route Registration Tests
# ═══════════════════════════════════════════════════════════════════════════

class TestNamespaceRegistration:
    """Verify that all Flask-RESTX namespaces and routes are registered."""

    def test_auth_namespace_registered(self, client):
        """Auth namespace /api/v1/auth/token endpoint exists."""
        resp = client.post(
            "/api/v1/auth/token",
            json={"username": "bad", "password": "bad", "department_code": "IT-001"},
        )
        assert resp.status_code == 401

    def test_compute_namespace_registered(self, client):
        """Compute namespace /api/v1/compute/vms endpoint exists."""
        resp = client.get("/api/v1/compute/vms", headers={"X-Role": "admin"})
        assert resp.status_code in (200, 403)

    def test_storage_namespace_registered(self, client):
        """Storage namespace /api/v1/storage/volumes endpoint exists."""
        resp = client.get("/api/v1/storage/volumes", headers={"X-Role": "admin"})
        assert resp.status_code in (200, 403)

    def test_network_namespace_registered(self, client):
        """Network namespace /api/v1/network/rules endpoint exists."""
        resp = client.get("/api/v1/network/rules", headers={"X-Role": "admin"})
        assert resp.status_code in (200, 403)

    def test_quota_namespace_registered(self, client):
        """Quota namespace /api/v1/quota/<dept> endpoint exists."""
        resp = client.get("/api/v1/quota/IT-001")
        assert resp.status_code in (200, 400)

    def test_non_existent_route_returns_404(self, client):
        """Unknown route returns 404."""
        resp = client.get("/api/v1/does-not-exist")
        assert resp.status_code == 404


# ═══════════════════════════════════════════════════════════════════════════
#  OpenAPI / Swagger Schema Tests
# ═══════════════════════════════════════════════════════════════════════════

class TestSwaggerSchema:
    """Test Swagger/OpenAPI schema generation."""

    def test_swagger_json_endpoint_exists(self, client):
        """The swagger.json endpoint returns 200."""
        resp = client.get("/api/v1/swagger.json")
        assert resp.status_code == 200

    def test_swagger_json_valid_json(self, client):
        """swagger.json returns valid JSON."""
        resp = client.get("/api/v1/swagger.json")
        data = json.loads(resp.data)
        assert "info" in data
        assert "paths" in data

    def test_swagger_contains_api_title(self, client):
        """swagger.json contains the API title."""
        resp = client.get("/api/v1/swagger.json")
        data = json.loads(resp.data)
        assert data["info"]["title"] == "Cloud Self-Service Portal API"

    def test_swagger_contains_api_version(self, client):
        """swagger.json contains the API version."""
        resp = client.get("/api/v1/swagger.json")
        data = json.loads(resp.data)
        assert data["info"]["version"] == "1.0"

    def test_swagger_contains_compute_paths(self, client):
        """swagger.json includes compute VM paths."""
        resp = client.get("/api/v1/swagger.json")
        data = json.loads(resp.data)
        paths = list(data["paths"].keys())
        assert any("/compute/vms" in p for p in paths)

    def test_swagger_contains_storage_paths(self, client):
        """swagger.json includes storage volume paths."""
        resp = client.get("/api/v1/swagger.json")
        data = json.loads(resp.data)
        paths = list(data["paths"].keys())
        assert any("/storage/volumes" in p for p in paths)

    def test_swagger_contains_network_paths(self, client):
        """swagger.json includes network rule paths."""
        resp = client.get("/api/v1/swagger.json")
        data = json.loads(resp.data)
        paths = list(data["paths"].keys())
        assert any("/network/rules" in p for p in paths)

    def test_swagger_contains_responses(self, client):
        """swagger.json includes response definitions."""
        resp = client.get("/api/v1/swagger.json")
        data = json.loads(resp.data)
        assert "responses" in data
        assert "paths" in data

    def test_swagger_contains_auth_paths(self, client):
        """swagger.json includes auth token path."""
        resp = client.get("/api/v1/swagger.json")
        data = json.loads(resp.data)
        paths = list(data["paths"].keys())
        assert any("/auth/token" in p for p in paths)

    def test_app_registers_api_models_extension(self, app):
        """create_app registers all 12 API models into app.extensions."""
        models = app.extensions.get("api_models", {})
        assert len(models) == 12
        assert "auth_token_request" in models
        assert "vm_request" in models


# ═══════════════════════════════════════════════════════════════════════════
#  Global Error Handler Tests
# ═══════════════════════════════════════════════════════════════════════════

class TestGlobalErrorHandlers:
    """Test Flask global error handlers return correct JSON."""

    def test_404_handler_returns_json(self, client):
        """404 error handler returns JSON with error key."""
        resp = client.get("/nonexistent-path-xyz")
        assert resp.status_code == 404
        data = json.loads(resp.data)
        assert "error" in data or "message" in data

    def test_400_error_via_bad_quota_request(self, client):
        """400 error via invalid department code in quota endpoint."""
        resp = client.get("/api/v1/quota/INVALID!!!")
        assert resp.status_code == 400

    def test_403_error_via_unauthorized_role(self, client):
        """403 error when viewer tries to create a VM."""
        resp = client.post(
            "/api/v1/compute/vms",
            json={
                "hostname": "test-vm",
                "vcpus": 2,
                "ram_gb": 4,
                "image": "ubuntu-22.04",
                "department_code": "IT-001",
            },
            headers={"X-Role": "viewer"},
        )
        assert resp.status_code == 403

    def test_401_error_handler(self, app):
        """401 error handler returns correct JSON."""
        from werkzeug.exceptions import Unauthorized
        with app.test_request_context():
            resp, status = app.error_handler_spec[None][401][Unauthorized](Unauthorized())
            assert status == 401

    def test_400_error_handler(self, app):
        """400 error handler returns correct JSON."""
        from werkzeug.exceptions import BadRequest
        with app.test_request_context():
            resp, status = app.error_handler_spec[None][400][BadRequest](BadRequest())
            assert status == 400
            assert resp.get_json()["error"] == "Bad Request"

    def test_403_error_handler(self, app):
        """403 error handler returns correct JSON."""
        from werkzeug.exceptions import Forbidden
        with app.test_request_context():
            resp, status = app.error_handler_spec[None][403][Forbidden](Forbidden())
            assert status == 403
            assert resp.get_json()["error"] == "Forbidden"

    def test_409_error_handler(self, app):
        """409 error handler returns correct JSON."""
        from werkzeug.exceptions import Conflict
        with app.test_request_context():
            resp, status = app.error_handler_spec[None][409][Conflict](Conflict())
            assert status == 409

    def test_502_error_handler(self, app):
        """502 error handler returns correct JSON."""
        from werkzeug.exceptions import BadGateway
        with app.test_request_context():
            resp, status = app.error_handler_spec[None][502][BadGateway](BadGateway())
            assert status == 502


# ═══════════════════════════════════════════════════════════════════════════
#  API Model Registration Tests
# ═══════════════════════════════════════════════════════════════════════════

class TestModelRegistration:
    """Test that API models are correctly defined and registered."""

    def _make_api(self):
        """Create a fresh Flask app + Api for model testing."""
        from flask import Flask
        from flask_restx import Api
        test_app = Flask(__name__)
        api = Api(test_app)
        return api

    def test_register_models_returns_dict(self):
        """register_models returns a dictionary of model objects."""
        api = self._make_api()
        models = register_models(api)
        assert isinstance(models, dict)

    def test_all_expected_models_registered(self):
        """All expected model keys are present."""
        api = self._make_api()
        models = register_models(api)
        expected_keys = [
            "auth_token_request", "auth_token_response",
            "vm_request", "vm_response", "vm_resize_request", "vm_action_request",
            "volume_request", "volume_response", "volume_attach_request",
            "firewall_rule_request", "firewall_rule_response",
            "quota_response",
        ]
        for key in expected_keys:
            assert key in models, f"Missing model: {key}"

    def test_vm_request_model_has_hostname_field(self):
        """VM request model includes hostname field."""
        api = self._make_api()
        models = register_models(api)
        assert "hostname" in models["vm_request"]

    def test_firewall_rule_request_has_cidr_field(self):
        """Firewall rule request model includes cidr_block field."""
        api = self._make_api()
        models = register_models(api)
        assert "cidr_block" in models["firewall_rule_request"]
