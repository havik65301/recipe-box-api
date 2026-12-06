# Acceptance report

45/45 existing curl requests passing; 1/1 new endpoint passing in 2/2 scenarios
(empty database and one private recipe). Five existing unittest cases pass.
No status-code or JSON-body differences were found against the pre-task working
tree baseline. Full output: [tests/curl_output.txt](tests/curl_output.txt).

The baseline was copied before the auth refactor. It includes the pre-existing
recipe-layer changes. The original plan contained no curl commands and incorrectly
named `/auth/register` and `/auth/login`; the working contract uses `/register`
and `/login`. The complete request inventory now lives in
[tests/curl_requests.md](tests/curl_requests.md). The Python runner executes real
curl against local HTTP servers, using temporary databases and fixture JWTs.
JSON key order is ignored. Login tokens are signature-verified, checked for a
one-hour lifetime, and compared by identity and role instead of dynamic bytes.
Empty 204 response bodies are checked as empty, shown as `null` in the transcript.

Coverage includes registration, duplicate username/email, missing fields, valid
and invalid login, public/private reads, missing/invalid/expired tokens, owner
and non-owner permissions, admin updates/deletes, CRUD validation/conflicts,
missing records, and the existing anonymous list behavior. This is a bounded
contract suite, not a claim about every possible malformed input.

## File tree

Top-level source and documentation (local environments, caches, secrets, and
database files omitted):

```text
recipe-box-api/
  .env.example
  .gitignore
  ACCEPTANCE_REPORT.md
  README.md
  REFACTOR_PLAN.md
  SECURITY_NOTES.md
  app/
    __init__.py
    config.py
    db.py
    routes/{__init__,auth,recipes}.py
    services/{__init__,auth_service,recipe_service}.py
  tests/
    test_recipes.py
    verify_contract.py
    contract_baseline.json
    curl_requests.md
    curl_output.txt
  check_user_pw.py
  init_db.py
  old_app.py
  requirements.txt
  security.py
  test.py
  wsgi.py
```

## Entry point (complete)

```python
from app import create_app

app = create_app()
```

No routes, SQL, or configuration decisions live in `wsgi.py`. `old_app.py` is a
compatibility launcher importing that app.

## Auth service (key parts)

```python
try:
    user_id = db.insert_user(username, email, hash_password(password))
except db.UserConflictError:
    raise AuthError("username or email already taken", "conflict") from None
return {"id": user_id, "username": username, "email": email}

user = db.find_user_by_username(username)
if not user or not verify_password(user["password_hash"], password):
    raise AuthError("invalid username or password", "credentials")
token = jwt.encode({
    "sub": str(user["id"]),
    "exp": datetime.now(timezone.utc) + timedelta(minutes=60),
    "role": user["role"],
}, JWT_SECRET, algorithm="HS256")
```

Full implementation: [app/services/auth_service.py](app/services/auth_service.py).
The service uses plain inputs and domain errors; auth routes map those errors to
HTTP status codes. Token decoding is also delegated to the service by the HTTP
auth helpers in `security.py`. All runtime auth SQL is in `app/db.py`.

## Representative curl output

```text
POST /register: 201 {"email": "owner@example.test", "id": 1, "username": "owner"}
POST /register: 409 {"error": "username or email already taken"}
POST /login: 401 {"error": "invalid username or password"}
GET /recipes/2: 403 {"error": "forbidden: you do not own this recipe"}
DELETE /recipes/1: 204 null
GET /recipes/count: 200 {"count": 0}
GET /recipes/count: 200 {"count": 1}
```

## Reproduce

```powershell
.\venv\Scripts\python.exe tests/verify_contract.py
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```

The contract runner compares against the committed pre-refactor baseline by
default. `--capture --root PATH` is only for intentionally capturing a new
baseline before a future refactor.
