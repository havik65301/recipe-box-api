from dotenv import load_dotenv

load_dotenv()

from flask import Flask, jsonify
from app.config import (
    Config,
    DevelopmentConfig,
    TestingConfig,
    ProductionConfig,
)
from app.db import close_db, init_db


def create_app(config_name="development"):
    app = Flask(__name__)
    app.config.from_object(Config)

    configs = {
        "development": DevelopmentConfig,
        "testing": TestingConfig,
        "production": ProductionConfig,
    }
    if config_name in configs:
        app.config.from_object(configs[config_name])

    from app.routes.auth import auth_bp
    from app.routes.recipes import recipes_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(recipes_bp)
    app.teardown_appcontext(close_db)

    with app.app_context():
        init_db()

    @app.get("/")
    def hello():
        return jsonify({
            "message": "Recipe Box API",
            "recipes": "/recipes",
        })

    return app