"""Recipe decisions using plain inputs and (body, status) results."""
from app import db


def recipe_to_dict(row):
    return {
        "id": row["id"],
        "title": row["title"],
        "ingredients": row["ingredients"],
        "instructions": row["instructions"],
        "is_public": bool(row["is_public"]),
    }


def list_recipes():
    return [recipe_to_dict(row) for row in db.list_recipes()], 200


def count_recipes():
    # Match the existing listing's visibility: all stored recipes.
    return {"count": db.count_recipes()}


def get_recipe(recipe_id, user_id=None):
    row = db.get_recipe(recipe_id)
    if row is None:
        return {"error": "recipe not found"}, 404
    if not row["is_public"]:
        if user_id is None:
            return {"error": "missing or invalid Authorization header"}, 401
        if row["owner_id"] is None or row["owner_id"] != user_id:
            return {"error": "forbidden: you do not own this recipe"}, 403
    return recipe_to_dict(row), 200


def create_recipe(user_id, data):
    if not data or not data.get("title") or not data.get("ingredients"):
        return {"error": "title and ingredients are required"}, 400
    try:
        row = db.insert_recipe(
            data["title"], data["ingredients"], data.get("instructions", ""),
            1 if data.get("is_public", True) else 0, user_id,
        )
    except db.RecipeConflictError:
        return {"error": "a recipe with that title already exists"}, 409
    return recipe_to_dict(row), 201


def authorize_recipe(recipe_id, user_id, role):
    row = db.get_recipe(recipe_id)
    if row is None:
        return {"error": "recipe not found"}, 404
    try:
        user_id = int(user_id) if user_id is not None else None
    except (ValueError, TypeError):
        return {"error": "invalid user id in token"}, 401
    if role != "admin" and (row["owner_id"] is None or row["owner_id"] != user_id):
        return {"error": "forbidden: you do not own this recipe"}, 403
    return None


def update_recipe(recipe_id, user_id, role, data):
    error = authorize_recipe(recipe_id, user_id, role)
    if error is not None:
        return error
    if not data:
        return {"error": "a JSON body is required"}, 400
    changes = {name: data[name] for name in ("title", "ingredients", "instructions")
               if name in data}
    if "is_public" in data:
        changes["is_public"] = 1 if data["is_public"] else 0
    if not changes:
        return {"error": "nothing to update"}, 400
    try:
        row = db.update_recipe(recipe_id, changes)
    except db.RecipeConflictError:
        return {"error": "a recipe with that title already exists"}, 409
    return recipe_to_dict(row), 200


def delete_recipe(recipe_id, user_id, role):
    error = authorize_recipe(recipe_id, user_id, role)
    if error is not None:
        return error
    if not db.delete_recipe(recipe_id):
        return {"error": "recipe not found"}, 404
    return None, 204
