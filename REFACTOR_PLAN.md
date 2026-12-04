## Current responsibilities in app.py

`app.py` currently handles six responsibilities: user registration, login, authentication checks, recipe CRUD, database access, and configuration.

## Planned module structure

The following structure is planned but has not yet been implemented:

- `app.py`: Create and start the Flask application and register routes.
- `auth.py`: Handle user registration, login, authentication helpers, and permission checks.
- `recipes.py`: Handle recipe CRUD routes and related logic.
- `config.py`: Manage configuration, including the database path, secret key, and debug setting.

## Refactoring constraint

The refactor may change only the internal organization of files and modules. The public API contract must remain unchanged, including URL paths, HTTP methods, request and response JSON, status codes, and authentication and authorization rules.

## Acceptance criteria: public API contract

The following behaviors must remain unchanged after the refactor:

1. **User registration**
   - Valid JSON sent to `POST /auth/register` creates a user and returns the same status code and JSON structure.
   - Registering an existing username returns the same error status code and response body.

2. **Login and token generation**
   - Valid credentials sent to `POST /auth/login` return the same status code and JSON structure, including a JWT token.
   - Invalid credentials return the same error status code and response body.

3. **Recipe creation**
   - A valid token and JSON sent to `POST /recipes` create a recipe with the same fields and return the same status code and response structure.

4. **Recipe listing**
   - `GET /recipes` with a valid token returns the current user’s recipes with the same status code and JSON structure.

5. **Recipe updates**
   - Owners can update their own recipes and receive the same status code and updated fields.
   - Attempts to update another user’s recipe produce the same authorization outcome, status code, and response body.

6. **Recipe deletion**
   - Owners can delete their own recipes, returning the same status code and removing the recipe.
   - Admins deleting another user’s recipe retain the existing behavior.
   - Users who are neither the owner nor an admin receive the same authorization error status code and response body.

   ## Refactor metrics

- Distinct responsibilities in app.py: 6
- Acceptance list items: 6
- After packaging, app/__init__.py has 248 lines.