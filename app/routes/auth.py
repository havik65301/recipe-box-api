import sqlite3
import jwt
import os

from flask import Blueprint, request, jsonify, g, current_app
from security import hash_password, verify_password, auth_required, enforce_recipe_owner_or_admin, JWT_SECRET
from datetime import datetime, timedelta


auth_bp = Blueprint("auth", __name__, url_prefix="")

@auth_bp.post("/register")
def register():
    from app import get_db
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "username, email, and password are required"}), 400

    username = (data.get("username") or "").strip()
    email = (data.get("email") or "").strip()
    password = (data.get("password") or "").strip()

    if not username or not email or not password:
        return jsonify({"error": "username, email, and password are required"}), 400
    
    password_hash = hash_password(password)
    db = get_db()

    try:
        cur = db.execute(
            "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
            (username, email, password_hash),
        )
        db.commit()
    except sqlite3.IntegrityError:
        # 409 conflict
        return jsonify({"error": "username or email already taken"}), 409

    return (
        jsonify(
            {
                "id": cur.lastrowid,
                "username": username,
                "email": email,
            }
        ),
        201,
    )

@auth_bp.post("/login")
def login():
    from app import get_db
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "username, and password are required"}), 400
    username = (data.get("username") or "").strip()
    password = (data.get("password") or "").strip()

    if not username or not password:
        return jsonify({"error": "username and password are required"}), 400

    db = get_db()
    user = db.execute(
        "SELECT id, username, password_hash, role FROM users WHERE username = ?",
        (username,),
    ).fetchone()

    if not user or not verify_password(user["password_hash"], password):
        return jsonify({"error": "invalid username or password"}), 401

    payload = {
        "sub": str(user["id"]),
        "exp": datetime.utcnow() + timedelta(minutes=60),
        "role": user["role"]
    }

    token = jwt.encode(payload, JWT_SECRET, algorithm="HS256")

    return jsonify({
        "message": "login successful",
        "user_id": user["id"],
        "username": user["username"],
        "role": user["role"],
        "token": token,
    }), 200