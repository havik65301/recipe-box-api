import os


class Config:
    DEBUG = os.getenv("DEBUG", "False")
    DATABASE = os.getenv("DATABASE", "recipes.db")
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///instance/recipes.db")
    #SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///instance/recipes_migrations_baseline.db")

class DevelopmentConfig(Config):
    DEBUG = True

class TestingConfig(Config):
    DEBUG = False
    TESTING = True
    DATABASE = "./recipes_test.db"

class ProductionConfig(Config):
    DEBUG = False
    TESTING = False