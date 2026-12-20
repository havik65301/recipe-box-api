"""Recipe decisions using plain inputs and (body, status) results."""
from flask import current_app
from flask import jsonify
import httpx
import asyncio

from app import db
from app.models import Rating, Recipe, User
from app.extensions import cache


def recipe_to_dict(recipe):
    return {
        "id": recipe.id,
        "title": recipe.title,
        "ingredients": recipe.ingredients,
        "instructions": recipe.instructions,
        "is_public": bool(recipe.is_public),
    }


def list_recipes():
    cached_recipes = cache.get("recipe_list")
    if cached_recipes is not None:
        return cached_recipes, 200
    recipes = [recipe_to_dict(row) for row in Recipe.query.all()]
    cache.set("recipe_list", recipes)
    return recipes, 200


def count_recipes():
    # Match the existing listing's visibility: all stored recipes.
    return {"count": Recipe.query.count()}, 200


def get_recipe(recipe_id, user_id=None):
    row = Recipe.query.get(recipe_id)
    if row is None:
        return {"error": "recipe not found"}, 404
    if not row.is_public:
        if user_id is None:
            return {"error": "missing or invalid Authorization header"}, 401
        if row.owner_id is None or row.owner_id != user_id:
            return {"error": "forbidden: you do not own this recipe"}, 403
    return recipe_to_dict(row), 200


def create_recipe(user_id, data):
    if not data or not data.get("title") or not data.get("ingredients"):
        return {"error": "title and ingredients are required"}, 400
    owner = User.query.get(user_id)
    if owner is None:
        return {"error": "owner user does not exist"}, 400
    try:
        row = Recipe(
            title=data["title"],
            ingredients=data["ingredients"],
            instructions=data.get("instructions", ""),
            is_public=1 if data.get("is_public", True) else 0,
            user_id=user_id
        )
        db.session.add(row)
        db.session.commit()
        cache.delete("recipe_list")  # Invalidate the cached recipe list
    except Exception as e:
        return {"error": "a recipe with that title already exists"}, 409
    return recipe_to_dict(row), 201


def authorize_recipe(recipe_id, user_id, role):
    row = Recipe.query.get(recipe_id)
    if row is None:
        return {"error": "recipe not found"}, 404
    try:
        user_id = int(user_id) if user_id is not None else None
    except (ValueError, TypeError):
        return {"error": "invalid user id in token"}, 401
    if role != "admin" and (row.user_id is None or row.user_id != user_id):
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
        row = Recipe.query.get(recipe_id)
        for attr, value in changes.items():
            setattr(row, attr, value)
        db.session.commit()
        cache.delete("recipe_list")  # Invalidate the cached recipe list
    except db.RecipeConflictError:
        return {"error": "a recipe with that title already exists"}, 409
    return recipe_to_dict(row), 200


def delete_recipe(recipe_id, user_id, role):
    error = authorize_recipe(recipe_id, user_id, role)
    if error is not None:
        return error

    row = Recipe.query.get(recipe_id)
    if row is None:
        return {"error": "recipe not found"}, 404

    db.session.delete(row)
    db.session.commit()
    cache.delete("recipe_list")  # Invalidate the cached recipe list
    return None, 204

def get_recipe_ratings(recipe_id):
    cache_key = f"recipe_ratings_{recipe_id}"

    # Return the cached summary if it exists.
    cached_rating = cache.get(cache_key)
    if cached_rating is not None:
        return cached_rating, 200

    row = Recipe.query.get(recipe_id)

    if row is None:
        return {"error": "recipe not found"}, 404

    ratings_count = len(row.ratings)
    average_rating = (
        sum(rating.rating for rating in row.ratings) / ratings_count
        if ratings_count > 0
        else "Not rated yet"
    )

    # Build the summary once.
    ratings_data = {
        "recipe_id": recipe_id,
        "average_rating": average_rating,
        "ratings_count": ratings_count,
    }

    # Cache the summary for 5 minutes.
    cache.set(cache_key, ratings_data, timeout=60)

    return ratings_data, 200

def add_recipe_rating(recipe_id, user_id, data):
    row = Recipe.query.get(recipe_id)
    if row is None:
        return {"error": "recipe not found"}, 404
    if not data or "rating" not in data:
        return {"error": "rating is required"}, 400
    try:
        rating_value = int(data["rating"])
        if rating_value < 1 or rating_value > 5:
            raise ValueError("Rating must be between 1 and 5")
    except (ValueError, TypeError):
        return {"error": "invalid rating value"}, 400

    # Check if the user has already rated this recipe
    existing_rating = next((r for r in row.ratings if r.user_id == user_id), None)
    if existing_rating:
        existing_rating.rating = rating_value
    else:
        new_rating = Rating(recipe_id=recipe_id, user_id=user_id, rating=rating_value)
        db.session.add(new_rating)

    db.session.commit()
    cache.delete("recipe_list") # Invalidate the cached recipe list
    cache.delete(f"recipe_ratings_{recipe_id}")  # Invalidate the cached recipe ratings
    return {"message": "Rating added/updated successfully"}, 201

async def async_test():
    base_url = current_app.config["SLOW_SERVICE_URL"]
    async with httpx.AsyncClient(base_url=base_url) as client:
        eggs_task = client.get("/eggs")
        milk_task = client.get("/milk")
        r1, r2 = await asyncio.gather(eggs_task, milk_task)

    data = {
        "eggs": r1.json(),
        "milk": r2.json()
    }
    return data, 200