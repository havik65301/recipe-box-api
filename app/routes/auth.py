"""HTTP translation for registration and login."""
from flask import Blueprint, jsonify, request
from app.services import auth_service
from app.extensions import limiter

auth_bp = Blueprint("auth", __name__)


def auth_response(operation, success_status):
    try:
        body = operation(request.get_json(silent=True))
    except auth_service.AuthError as error:
        status = {"validation": 400, "credentials": 401, "conflict": 409}[error.kind]
        return jsonify({"error": str(error)}), status
    return jsonify(body), success_status


@auth_bp.post("/register")
@limiter.limit("10 per minute")  # Limit to 10 registration attempts per minute
def register():
    return auth_response(auth_service.register_user, 201)

@auth_bp.post("/login")
@limiter.limit("5 per minute")  # Limit to 5 login attempts per minute
def login():
    return auth_response(auth_service.authenticate_user, 200)
