import sqlite3
import jwt

from flask import Blueprint, request, jsonify, g
from security import auth_required, enforce_recipe_owner_or_admin, JWT_SECRET




recipes_bp = Blueprint("recipes", __name__, url_prefix="/recipes")

@recipes_bp.get("")
def list_recipes():
    from app import get_db, recipe_to_dict
    rows = get_db().execute("SELECT * FROM recipes ORDER BY id").fetchall()
    return jsonify([recipe_to_dict(r) for r in rows])

@recipes_bp.get("/<int:recipe_id>")
def get_recipe(recipe_id):
    from app import get_db, recipe_to_dict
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

@recipes_bp.post("")
@auth_required
def create_recipe():
    from app import get_db, recipe_to_dict
    user_id = g.user_id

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

@recipes_bp.patch("/<int:recipe_id>")
@auth_required
def update_recipe(recipe_id):
    from app import get_db, recipe_to_dict
    db = get_db()

    result = enforce_recipe_owner_or_admin(db, recipe_id)
    if isinstance(result, tuple):
        # error response from helper
        return result

    recipe = result  # currently not used later, but available if you want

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

@recipes_bp.delete("/<int:recipe_id>")
@auth_required
def delete_recipe(recipe_id):
    from app import get_db, recipe_to_dict
    db = get_db()

    result = enforce_recipe_owner_or_admin(db, recipe_id)
    if isinstance(result, tuple):
        # error response from helper
        return result

    recipe = result  # currently not used later, but available if you want

    db = get_db()
    cur = db.execute("DELETE FROM recipes WHERE id = ?", (recipe_id,))
    db.commit()
    if cur.rowcount == 0:
        return jsonify({"error": "recipe not found"}), 404
    return "", 204