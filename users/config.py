import os


class UsersConfig:
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "USERS_DATABASE_URL",
        "sqlite:///instance/users.db",
    )
