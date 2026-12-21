from pathlib import Path

from flask import Flask
from users.extensions import db, migrate
from users.config import UsersConfig


def create_app():
    app = Flask(__name__)
    app.config.from_object(UsersConfig)
    db.init_app(app)
    with app.app_context():
        database_url = db.engine.url
        if database_url.get_backend_name() == "sqlite" and database_url.database not in (
            None,
            ":memory:",
        ):
            Path(database_url.database).parent.mkdir(parents=True, exist_ok=True)
    migrate.init_app(app, db)
    from users import models  # noqa: F401  <-- important for migrations

    @app.get("/health")
    def health():
        return {"status": "ok", "service": "users"}

    return app