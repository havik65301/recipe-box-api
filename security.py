import jwt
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
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "missing or invalid Authorization header"}), 401

        token = auth_header.removeprefix("Bearer ").strip()

        try:
            decoded = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "token has expired"}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": "invalid token"}), 401

        # Store identity on `g` so routes can use it
        g.user_id = decoded.get("sub")
        g.role = decoded.get("role", "user")

        return f(*args, **kwargs)
    return wrapper

def enforce_recipe_owner_or_admin(db, recipe_id):
    # 1️⃣ Load recipe
    recipe = db.execute(
        "SELECT * FROM recipes WHERE id = ?", (recipe_id,)
    ).fetchone()
    if recipe is None:
        return jsonify({"error": "recipe not found"}), 404

    owner_id = recipe["owner_id"]

    # 2️⃣ Get identity from g (set by auth_required)
    user_id = g.user_id
    role = g.role

    # 3️⃣ Validate user_id shape
    try:
        user_id_int = int(user_id) if user_id is not None else None
    except ValueError:
        return jsonify({"error": "invalid user id in token"}), 401

    # 4️⃣ Enforce ownership OR admin
    if role != "admin" and (owner_id is None or owner_id != user_id_int):
        return jsonify({"error": "forbidden: you do not own this recipe"}), 403

    # ✅ All good: return the recipe row
    return recipe