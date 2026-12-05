import os


class Config:
    DEBUG = os.getenv("DEBUG", "False")
    DATABASE = os.getenv("DATABASE", "./recipes.db")

class DevelopmentConfig(Config):
    DEBUG = True

class TestingConfig(Config):
    DEBUG = False
    TESTING = True

class ProductionConfig(Config):
    DEBUG = False
    TESTING = False