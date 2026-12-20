from flask import Blueprint, request, jsonify, g

from security import auth_required, recipe_reader_identity
from app.services import recipe_service


recipes_bp = Blueprint("recipes", __name__, url_prefix="/recipes")


@recipes_bp.get("/count")
def count_recipes():
    return jsonify(recipe_service.count_recipes()), 200


@recipes_bp.get("")
def list_recipes():
    body, status = recipe_service.list_recipes()
    return jsonify(body), status


@recipes_bp.get("/<int:recipe_id>")
def get_recipe(recipe_id):
    body, status = recipe_service.get_recipe(recipe_id)
    if status == 401:
        user_id, error = recipe_reader_identity()
        if error is not None:
            return error
        body, status = recipe_service.get_recipe(recipe_id, user_id)
    return jsonify(body), status


@recipes_bp.post("")
@auth_required
def create_recipe():
    body, status = recipe_service.create_recipe(g.user_id, request.get_json(silent=True))
    return jsonify(body), status


@recipes_bp.patch("/<int:recipe_id>")
@auth_required
def update_recipe(recipe_id):
    body, status = recipe_service.update_recipe(
        recipe_id, g.user_id, g.role, request.get_json(silent=True)
    )
    return jsonify(body), status


@recipes_bp.delete("/<int:recipe_id>")
@auth_required
def delete_recipe(recipe_id):
    body, status = recipe_service.delete_recipe(recipe_id, g.user_id, g.role)
    if status == 204:
        return "", status
    return jsonify(body), status

@recipes_bp.get("/<int:recipe_id>/ratings")
def get_recipe_ratings(recipe_id):
    body, status = recipe_service.get_recipe_ratings(recipe_id)
    return jsonify(body), status

@recipes_bp.post("/<int:recipe_id>/ratings")
@auth_required
def add_recipe_rating(recipe_id):
    body, status = recipe_service.add_recipe_rating(
        recipe_id, g.user_id, request.get_json(silent=True)
    )
    return jsonify(body), status

@recipes_bp.get("/async-test")
async def async_test():
    body, status = await recipe_service.async_test()
    return jsonify(body), status