# Curl contract requests

Run `python tests/verify_contract.py` to execute these requests with fresh databases, fixture tokens, and status/body comparisons. Tokens below are placeholders for the fixture JWTs created by the runner (owner 1, other 2, admin 3, expired, or invalid).

```sh
# home
curl -sS -X GET http://127.0.0.1:5000/ -w '\n%{http_code}'

# register owner
curl -sS -X POST http://127.0.0.1:5000/register -w '\n%{http_code}' -H 'Content-Type: application/json' --data-raw '{"username": "owner", "email": "owner@example.test", "password": "test-password"}'

# register other
curl -sS -X POST http://127.0.0.1:5000/register -w '\n%{http_code}' -H 'Content-Type: application/json' --data-raw '{"username": "other", "email": "other@example.test", "password": "test-password"}'

# duplicate username
curl -sS -X POST http://127.0.0.1:5000/register -w '\n%{http_code}' -H 'Content-Type: application/json' --data-raw '{"username": "owner", "email": "new@example.test", "password": "pw"}'

# duplicate email
curl -sS -X POST http://127.0.0.1:5000/register -w '\n%{http_code}' -H 'Content-Type: application/json' --data-raw '{"username": "new", "email": "owner@example.test", "password": "pw"}'

# register missing fields None
curl -sS -X POST http://127.0.0.1:5000/register -w '\n%{http_code}'

# register missing fields {}
curl -sS -X POST http://127.0.0.1:5000/register -w '\n%{http_code}' -H 'Content-Type: application/json' --data-raw '{}'

# register missing fields {'username': ' '}
curl -sS -X POST http://127.0.0.1:5000/register -w '\n%{http_code}' -H 'Content-Type: application/json' --data-raw '{"username": " "}'

# register missing fields {'username': 'x', 'email': 'x'}
curl -sS -X POST http://127.0.0.1:5000/register -w '\n%{http_code}' -H 'Content-Type: application/json' --data-raw '{"username": "x", "email": "x"}'

# login
curl -sS -X POST http://127.0.0.1:5000/login -w '\n%{http_code}' -H 'Content-Type: application/json' --data-raw '{"username": "owner", "password": "test-password"}'

# login invalid None
curl -sS -X POST http://127.0.0.1:5000/login -w '\n%{http_code}'

# login invalid {}
curl -sS -X POST http://127.0.0.1:5000/login -w '\n%{http_code}' -H 'Content-Type: application/json' --data-raw '{}'

# login invalid {'username': 'owner'}
curl -sS -X POST http://127.0.0.1:5000/login -w '\n%{http_code}' -H 'Content-Type: application/json' --data-raw '{"username": "owner"}'

# login invalid {'username': 'owner', 'password': 'wrong'}
curl -sS -X POST http://127.0.0.1:5000/login -w '\n%{http_code}' -H 'Content-Type: application/json' --data-raw '{"username": "owner", "password": "wrong"}'

# login invalid {'username': 'absent', 'password': 'pw'}
curl -sS -X POST http://127.0.0.1:5000/login -w '\n%{http_code}' -H 'Content-Type: application/json' --data-raw '{"username": "absent", "password": "pw"}'

# create unauthenticated
curl -sS -X POST http://127.0.0.1:5000/recipes -w '\n%{http_code}' -H 'Content-Type: application/json' --data-raw '{}'

# create invalid
curl -sS -X POST http://127.0.0.1:5000/recipes -w '\n%{http_code}' -H 'Authorization: Bearer <fixture-token>' -H 'Content-Type: application/json' --data-raw '{}'

# create
curl -sS -X POST http://127.0.0.1:5000/recipes -w '\n%{http_code}' -H 'Authorization: Bearer <fixture-token>' -H 'Content-Type: application/json' --data-raw '{"title": "Toast", "ingredients": "bread"}'

# create duplicate
curl -sS -X POST http://127.0.0.1:5000/recipes -w '\n%{http_code}' -H 'Authorization: Bearer <fixture-token>' -H 'Content-Type: application/json' --data-raw '{"title": "Toast", "ingredients": "bread"}'

# create private
curl -sS -X POST http://127.0.0.1:5000/recipes -w '\n%{http_code}' -H 'Authorization: Bearer <fixture-token>' -H 'Content-Type: application/json' --data-raw '{"title": "Secret", "ingredients": "salt", "is_public": false}'

# list anonymous
curl -sS -X GET http://127.0.0.1:5000/recipes -w '\n%{http_code}'

# list authenticated
curl -sS -X GET http://127.0.0.1:5000/recipes -w '\n%{http_code}' -H 'Authorization: Bearer <fixture-token>'

# read public
curl -sS -X GET http://127.0.0.1:5000/recipes/1 -w '\n%{http_code}' -H 'Authorization: Bearer <fixture-token>'

# read missing
curl -sS -X GET http://127.0.0.1:5000/recipes/999 -w '\n%{http_code}'

# read private missing
curl -sS -X GET http://127.0.0.1:5000/recipes/2 -w '\n%{http_code}'

# read private invalid
curl -sS -X GET http://127.0.0.1:5000/recipes/2 -w '\n%{http_code}' -H 'Authorization: Bearer <fixture-token>'

# read private expired
curl -sS -X GET http://127.0.0.1:5000/recipes/2 -w '\n%{http_code}' -H 'Authorization: Bearer <fixture-token>'

# read private owner
curl -sS -X GET http://127.0.0.1:5000/recipes/2 -w '\n%{http_code}' -H 'Authorization: Bearer <fixture-token>'

# read private other
curl -sS -X GET http://127.0.0.1:5000/recipes/2 -w '\n%{http_code}' -H 'Authorization: Bearer <fixture-token>'

# read private admin
curl -sS -X GET http://127.0.0.1:5000/recipes/2 -w '\n%{http_code}' -H 'Authorization: Bearer <fixture-token>'

# read private bad identity
curl -sS -X GET http://127.0.0.1:5000/recipes/2 -w '\n%{http_code}' -H 'Authorization: Bearer <fixture-token>'

# patch unauthenticated
curl -sS -X PATCH http://127.0.0.1:5000/recipes/1 -w '\n%{http_code}' -H 'Content-Type: application/json' --data-raw '{}'

# patch forbidden
curl -sS -X PATCH http://127.0.0.1:5000/recipes/1 -w '\n%{http_code}' -H 'Authorization: Bearer <fixture-token>' -H 'Content-Type: application/json' --data-raw '{}'

# patch missing
curl -sS -X PATCH http://127.0.0.1:5000/recipes/999 -w '\n%{http_code}' -H 'Authorization: Bearer <fixture-token>' -H 'Content-Type: application/json' --data-raw '{}'

# patch empty
curl -sS -X PATCH http://127.0.0.1:5000/recipes/1 -w '\n%{http_code}' -H 'Authorization: Bearer <fixture-token>' -H 'Content-Type: application/json' --data-raw '{}'

# patch unknown
curl -sS -X PATCH http://127.0.0.1:5000/recipes/1 -w '\n%{http_code}' -H 'Authorization: Bearer <fixture-token>' -H 'Content-Type: application/json' --data-raw '{"unknown": 1}'

# patch duplicate
curl -sS -X PATCH http://127.0.0.1:5000/recipes/1 -w '\n%{http_code}' -H 'Authorization: Bearer <fixture-token>' -H 'Content-Type: application/json' --data-raw '{"title": "Secret"}'

# patch owner
curl -sS -X PATCH http://127.0.0.1:5000/recipes/1 -w '\n%{http_code}' -H 'Authorization: Bearer <fixture-token>' -H 'Content-Type: application/json' --data-raw '{"instructions": "Toast it", "is_public": false}'

# patch admin
curl -sS -X PATCH http://127.0.0.1:5000/recipes/1 -w '\n%{http_code}' -H 'Authorization: Bearer <fixture-token>' -H 'Content-Type: application/json' --data-raw '{"title": "Admin toast"}'

# delete unauthenticated
curl -sS -X DELETE http://127.0.0.1:5000/recipes/1 -w '\n%{http_code}'

# delete forbidden
curl -sS -X DELETE http://127.0.0.1:5000/recipes/1 -w '\n%{http_code}' -H 'Authorization: Bearer <fixture-token>'

# delete owner
curl -sS -X DELETE http://127.0.0.1:5000/recipes/1 -w '\n%{http_code}' -H 'Authorization: Bearer <fixture-token>'

# delete missing
curl -sS -X DELETE http://127.0.0.1:5000/recipes/1 -w '\n%{http_code}' -H 'Authorization: Bearer <fixture-token>'

# delete admin
curl -sS -X DELETE http://127.0.0.1:5000/recipes/2 -w '\n%{http_code}' -H 'Authorization: Bearer <fixture-token>'

# list empty
curl -sS -X GET http://127.0.0.1:5000/recipes -w '\n%{http_code}'

# New endpoint
curl -sS http://127.0.0.1:5000/recipes/count -w '\n%{http_code}'
```
