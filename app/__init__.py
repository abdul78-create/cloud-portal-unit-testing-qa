"""
Cloud Self Service Portal - Flask Application Factory
======================================================
Reference implementation of service.cloud.gov.in backend for unit-testing
demonstration purposes (NIC Cloud Technology Problem Statement-1).

Uses flask-restx as a Python 3.10+ compatible drop-in replacement for
flask-restplus (Werkzeug >= 2.1 compatibility).
"""

from flask import Flask, jsonify
from flask_restx import Api


def create_app(config=None):
    """Application factory for the Cloud Self-Service Portal."""
    app = Flask(__name__)

    # Default configuration
    app.config["TESTING"] = False
    app.config["MAX_VCPU_PER_DEPT"] = 128
    app.config["MAX_RAM_GB_PER_DEPT"] = 512
    app.config["MAX_STORAGE_GB_PER_DEPT"] = 10240
    app.config["SECRET_KEY"] = "cloud-portal-secret"

    if config:
        app.config.update(config)

    # Initialize Flask-RESTX Api
    api = Api(
        app,
        version="1.0",
        title="Cloud Self-Service Portal API",
        description="NIC Cloud Technology - Government Cloud Resource Management",
        prefix="/api/v1",
        doc="/api/v1/docs",
    )

    # Register API models for OpenAPI/Swagger definitions
    from app.models import register_models
    app.extensions["api_models"] = register_models(api)

    # Register namespaces (imported here to avoid circular imports)
    from app.resources import (
        auth_ns,
        compute_ns,
        storage_ns,
        network_ns,
        quota_ns,
    )

    api.add_namespace(auth_ns, path="/auth")
    api.add_namespace(compute_ns, path="/compute")
    api.add_namespace(storage_ns, path="/storage")
    api.add_namespace(network_ns, path="/network")
    api.add_namespace(quota_ns, path="/quota")

    # ── Global HTTP Error Handlers ──────────────────────────────────────
    @app.errorhandler(400)
    def bad_request(error):
        return jsonify({"error": "Bad Request", "message": str(error)}), 400

    @app.errorhandler(401)
    def unauthorized(error):
        return jsonify({"error": "Unauthorized", "message": str(error)}), 401

    @app.errorhandler(403)
    def forbidden(error):
        return jsonify({"error": "Forbidden", "message": str(error)}), 403

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({"error": "Not Found", "message": str(error)}), 404

    @app.errorhandler(409)
    def conflict(error):
        return jsonify({"error": "Conflict", "message": str(error)}), 409

    @app.errorhandler(502)
    def bad_gateway(error):
        return jsonify({"error": "Bad Gateway", "message": str(error)}), 502

    return app
