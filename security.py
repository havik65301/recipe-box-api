import os
from werkzeug.security import generate_password_hash, check_password_hash
from flask import request, jsonify, g

JWT_SECRET = os.getenv("JWT_SECRET")
if not JWT_SECRET:
    raise ValueError("JWT_SECRET environment variable is not set. Please set it in your .env file.")

def hash_password(plain_password: str) -> str:
    """Return a one-way hash of the given plaintext password."""
    return generate_password_hash(plain_password)


def verify_password(stored_hash: str, candidate_password: str) -> bool:
    """Return True if the candidate password matches the stored hash."""
    return check_password_hash(stored_hash, candidate_password)

from functools import wraps

def auth_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        from app.services.auth_service import AuthError, decode_token
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "missing or invalid Authorization header"}), 401

        token = auth_header.removeprefix("Bearer ").strip()

        try:
            decoded = decode_token(token)
        except AuthError as error:
            return jsonify({"error": str(error)}), 401

        # Store identity on `g` so routes can use it
        g.user_id = decoded.get("sub")
        g.role = decoded.get("role", "user")

        return f(*args, **kwargs)
    return wrapper

def recipe_reader_identity():
    """Translate a private-read Authorization header into a user ID."""
    from app.services.auth_service import AuthError, decode_token, reader_user_id
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        return None, (jsonify({"error": "missing or invalid Authorization header"}), 401)
    token = auth_header.removeprefix("Bearer ").strip()
    try:
        user_id = reader_user_id(decode_token(token))
    except AuthError as error:
        return None, (jsonify({"error": str(error)}), 401)
    return user_id, None
