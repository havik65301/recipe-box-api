"""SQLite connections, schema, and recipe persistence."""
import sqlite3

from flask import current_app, g


class RecipeConflictError(Exception):
    """A recipe write violated a database constraint."""


class UserConflictError(Exception):
    """A user write violated a database constraint."""


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'user'
);
CREATE TABLE IF NOT EXISTS recipes (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL UNIQUE,
    ingredients TEXT NOT NULL,
    instructions TEXT NOT NULL DEFAULT '',
    is_public INTEGER NOT NULL DEFAULT 1,
    owner_id INTEGER REFERENCES users(id)
);
"""


def connect_database(path):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def get_db():
    if "db" not in g:
        g.db = connect_database(current_app.config["DATABASE"])
    return g.db


def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(db=None):
    connection = db if db is not None else get_db()
    connection.executescript(SCHEMA)


def list_recipes():
    return get_db().execute("SELECT * FROM recipes ORDER BY id").fetchall()


def count_recipes():
    return get_db().execute("SELECT COUNT(*) FROM recipes").fetchone()[0]


def insert_user(username, email, password_hash):
    connection = get_db()
    try:
        cursor = connection.execute(
            "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
            (username, email, password_hash),
        )
        connection.commit()
    except sqlite3.IntegrityError:
        connection.rollback()
        raise UserConflictError() from None
    return cursor.lastrowid


def find_user_by_username(username):
    return get_db().execute(
        "SELECT id, username, password_hash, role FROM users WHERE username = ?",
        (username,),
    ).fetchone()


def get_recipe(recipe_id):
    return get_db().execute(
        "SELECT * FROM recipes WHERE id = ?", (recipe_id,)
    ).fetchone()


def insert_recipe(title, ingredients, instructions, is_public, owner_id):
    db = get_db()
    try:
        cur = db.execute(
            "INSERT INTO recipes (title, ingredients, instructions, is_public, owner_id)"
            " VALUES (?, ?, ?, ?, ?)",
            (title, ingredients, instructions, is_public, owner_id),
        )
        db.commit()
    except sqlite3.IntegrityError as error:
        db.rollback()
        raise RecipeConflictError() from error
    return get_recipe(cur.lastrowid)


def update_recipe(recipe_id, changes):
    # Column names come only from this allowlist; values remain parameters.
    columns = [name for name in ("title", "ingredients", "instructions", "is_public")
               if name in changes]
    fields = ", ".join(f"{name} = ?" for name in columns)
    values = [changes[name] for name in columns] + [recipe_id]
    db = get_db()
    try:
        db.execute(f"UPDATE recipes SET {fields} WHERE id = ?", values)
        db.commit()
    except sqlite3.IntegrityError as error:
        db.rollback()
        raise RecipeConflictError() from error
    return get_recipe(recipe_id)


def delete_recipe(recipe_id):
    db = get_db()
    cur = db.execute("DELETE FROM recipes WHERE id = ?", (recipe_id,))
    db.commit()
    return cur.rowcount > 0
