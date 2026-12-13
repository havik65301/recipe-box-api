import os


class Config:
    DEBUG = os.getenv("DEBUG", "False")
    DATABASE = os.getenv("DATABASE", "recipes.db")
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///instance/recipes.db")
    #SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///instance/fresh_recipes.db
    CACHE_TYPE = "SimpleCache"
    CACHE_DEFAULT_TIMEOUT = 60

class DevelopmentConfig(Config):
    DEBUG = True

class TestingConfig(Config):
    DEBUG = False
    TESTING = True
    DATABASE = "./recipes_test.db"

class ProductionConfig(Config):
    DEBUG = False
    TESTING = False