import sqlite3
import os
import jwt

from dotenv import load_dotenv
from flask import Flask, request, jsonify, g, current_app
from security import hash_password, verify_password, auth_required, enforce_recipe_owner_or_admin, JWT_SECRET
from app.config import Config, DevelopmentConfig, TestingConfig, ProductionConfig
from app.routes.auth import auth_bp
from app.routes.recipes import recipes_bp

load_dotenv()

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db

def recipe_to_dict(row):
    return {
        "id": row["id"],
        "title": row["title"],
        "ingredients": row["ingredients"],
        "instructions": row["instructions"],
        "is_public": bool(row["is_public"]),
    }

def create_app(config_name="development"):
    app = Flask(__name__)
    app.config.from_object(Config)
    app.register_blueprint(auth_bp)
    app.register_blueprint(recipes_bp)
    if config_name == "development":
        app.config.from_object(DevelopmentConfig)
    elif config_name == "testing":
        app.config.from_object(TestingConfig)
    elif config_name == "production":
        app.config.from_object(ProductionConfig)

    @app.teardown_appcontext
    def close_db(exception):
        db = g.pop("db", None)
        if db is not None:
            db.close()


    @app.get("/")
    def hello():
        return jsonify({"message": "Recipe Box API", "recipes": "/recipes"})

    return app