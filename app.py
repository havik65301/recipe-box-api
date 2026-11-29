import sqlite3
import os
import jwt

from dotenv import load_dotenv
from flask import Flask, g, jsonify, request
from security import hash_password, verify_password
from datetime import datetime, timedelta

DATABASE = "recipes.db"

load_dotenv()
JWT_SECRET = os.getenv("JWT_SECRET")

app = Flask(__name__)


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(exception):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def recipe_to_dict(row):
    return {
        "id": row["id"],
        "title": row["title"],
        "ingredients": row["ingredients"],
        "instructions": row["instructions"],
        "is_public": bool(row["is_public"]),
    }


@app.get("/")
def hello():
    return jsonify({"message": "Recipe Box API", "recipes": "/recipes"})


@app.get("/recipes")
def list_recipes():
    rows = get_db().execute("SELECT * FROM recipes ORDER BY id").fetchall()
    return jsonify([recipe_to_dict(r) for r in rows])


@app.get("/recipes/<int:recipe_id>")
def get_recipe(recipe_id):
    row = get_db().execute(
        "SELECT * FROM recipes WHERE id = ?", (recipe_id,)
    ).fetchone()
    if row is None:
        return jsonify({"error": "recipe not found"}), 404
    
    if not row["is_public"]:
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

        user_id = decoded.get("sub")
        if user_id is None:
            return jsonify({"error": "invalid user id in token"}), 401
        if row["owner_id"] is None or row["owner_id"] != int(user_id):
            return jsonify({"error": "forbidden: you do not own this recipe"}), 403
        return jsonify(recipe_to_dict(row))

    return jsonify(recipe_to_dict(row))


@app.post("/recipes")
def create_recipe():
    # 🔐 1. Read and validate Authorization header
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

    # At this point the token is verified ✅
    user_id = decoded.get("sub")

    # (We won’t use user_id for ownership yet in this lesson.)

    data = request.get_json(silent=True)
    if not data or not data.get("title") or not data.get("ingredients"):
        return jsonify({"error": "title and ingredients are required"}), 400
    db = get_db()
    try:
        cur = db.execute(
            "INSERT INTO recipes (title, ingredients, instructions, is_public, owner_id)"
            " VALUES (?, ?, ?, ?, ?)",
            (
                data["title"],
                data["ingredients"],
                data.get("instructions", ""),
                1 if data.get("is_public", True) else 0,
                user_id,  # 👈 stamp the owner
            ),
        )
        db.commit()
    except sqlite3.IntegrityError:
        return jsonify({"error": "a recipe with that title already exists"}), 409
    row = db.execute(
        "SELECT * FROM recipes WHERE id = ?", (cur.lastrowid,)
    ).fetchone()
    return jsonify(recipe_to_dict(row)), 201


@app.patch("/recipes/<int:recipe_id>")
def update_recipe(recipe_id):
    # 🔐 Require a valid Bearer token (existing auth code)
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

    user_id = decoded.get("sub")
    role = decoded.get("role", "user")  # 👈 default to 'user' if missing

    db = get_db()

    # 1️⃣ Load recipe to check ownership
    recipe = db.execute(
        "SELECT * FROM recipes WHERE id = ?", (recipe_id,)
    ).fetchone()
    if recipe is None:
        return jsonify({"error": "recipe not found"}), 404

    # 2️⃣ Enforce ownership
    owner_id = recipe["owner_id"]
    try:
        user_id_int = int(user_id) if user_id is not None else None
    except ValueError:
        return jsonify({"error": "invalid user id in token"}), 401

    # 🔐 Ownership OR admin override
    if role != "admin" and (owner_id is None or owner_id != user_id_int):
        return jsonify({"error": "forbidden: you do not own this recipe"}), 403

    # 3️⃣ Existing update logic
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "a JSON body is required"}), 400

    fields, values = [], []
    for column in ("title", "ingredients", "instructions"):
        if column in data:
            fields.append(f"{column} = ?")
            values.append(data[column])
    if "is_public" in data:
        fields.append("is_public = ?")
        values.append(1 if data["is_public"] else 0)
    if not fields:
        return jsonify({"error": "nothing to update"}), 400

    values.append(recipe_id)

    try:
        cur = db.execute(
            f"UPDATE recipes SET {', '.join(fields)} WHERE id = ?", values
        )
        db.commit()
    except sqlite3.IntegrityError:
        return jsonify({"error": "a recipe with that title already exists"}), 409

    row = db.execute(
        "SELECT * FROM recipes WHERE id = ?", (recipe_id,)
    ).fetchone()
    return jsonify(recipe_to_dict(row))


@app.delete("/recipes/<int:recipe_id>")
def delete_recipe(recipe_id):
    # 🔐 Require a valid Bearer token (existing auth code)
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

    user_id = decoded.get("sub")
    role = decoded.get("role", "user")  # 👈 default to 'user' if missing

    db = get_db()

    # 1️⃣ Load recipe to check ownership
    recipe = db.execute(
        "SELECT * FROM recipes WHERE id = ?", (recipe_id,)
    ).fetchone()
    if recipe is None:
        return jsonify({"error": "recipe not found"}), 404

    # 2️⃣ Enforce ownership
    owner_id = recipe["owner_id"]
    try:
        user_id_int = int(user_id) if user_id is not None else None
    except ValueError:
        return jsonify({"error": "invalid user id in token"}), 401

    # 🔐 Ownership OR admin override
    if role != "admin" and (owner_id is None or owner_id != user_id_int):
        return jsonify({"error": "forbidden: you do not own this recipe"}), 403

    db = get_db()
    cur = db.execute("DELETE FROM recipes WHERE id = ?", (recipe_id,))
    db.commit()
    if cur.rowcount == 0:
        return jsonify({"error": "recipe not found"}), 404
    return "", 204

@app.post("/register")
def register():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "username, email, and password are required"}), 400

    username = (data.get("username") or "").strip()
    email = (data.get("email") or "").strip()
    password = (data.get("password") or "").strip()

    if not username or not email or not password:
        return jsonify({"error": "username, email, and password are required"}), 400
    
    db = get_db()
    password_hash = hash_password(password)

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

@app.post("/login")
def login():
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

if __name__ == "__main__":
    app.run(debug=True)
