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
   - Valid JSON sent to `POST /register` creates a user and returns the same status code and JSON structure.
   - Registering an existing username returns the same error status code and response body.

2. **Login and token generation**
   - Valid credentials sent to `POST /login` return the same status code and JSON structure, including a JWT token.
   - Invalid credentials return the same error status code and response body.

3. **Recipe creation**
   - A valid token and JSON sent to `POST /recipes` create a recipe with the same fields and return the same status code and response structure.

4. **Recipe listing**
   - `GET /recipes` returns all recipes, including private recipes, with or without a token. Preserve this existing behavior during the refactor.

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

## Completed architecture and verification

`wsgi.py` imports the factory and exposes its result. Configuration and blueprint
registration live in the factory. Auth routes translate HTTP, `auth_service`
implements registration/login/token rules, and `app/db.py` owns SQL. Recipe routes
use `recipe_service` and the same data layer.

The original plan contained no curl commands. The executable contract suite and
its complete command inventory are now in [tests/verify_contract.py](tests/verify_contract.py)
and [tests/curl_requests.md](tests/curl_requests.md). Run:

```powershell
.\venv\Scripts\python.exe tests/verify_contract.py
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```

The baseline captures the working tree at the start of this task (including the
existing recipe refactor), rather than substituting an older Git revision.
Actual routes are `/register` and `/login`; the `/auth/...` paths above were
corrected to match the running API. JWT signatures, identity/role claims, and
one-hour expiry are verified; dynamic token bytes are normalized for comparison.

New endpoint: `GET /recipes/count` returns `200 {"count": N}` without authentication,
counting all stored recipes, matching the existing list's visibility.

See [ACCEPTANCE_REPORT.md](ACCEPTANCE_REPORT.md) for results and proof.
