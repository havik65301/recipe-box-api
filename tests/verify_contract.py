"""Exercise real HTTP with curl.exe (curl on Unix) and compare baseline JSON.

Run: python tests/verify_contract.py
Capture before a refactor: python tests/verify_contract.py --capture --root PATH
Only temporary databases and a local HTTP server are used.
"""
import argparse
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import shutil
import site
import socket
import subprocess
import sys
import tempfile
import time

import jwt

ROOT = Path(__file__).resolve().parents[1]
SECRET = "contract-verification-secret-for-tests-only"
BASELINE = ROOT / "tests/contract_baseline.json"


def token(user="1", role="user", expired=False):
    return jwt.encode({"sub": user, "role": role,
                       "exp": datetime.now(timezone.utc) + timedelta(minutes=-1 if expired else 60)},
                      SECRET, algorithm="HS256")


def cases():
    owner, other, admin = token(), token("2"), token("3", "admin")
    yield "home", "GET", "/", None, None, 200
    for name in ("owner", "other"):
        data = {"username": name, "email": name + "@example.test", "password": "test-password"}
        yield "register " + name, "POST", "/register", data, None, 201
    yield "duplicate username", "POST", "/register", {"username": "owner", "email": "new@example.test", "password": "pw"}, None, 409
    yield "duplicate email", "POST", "/register", {"username": "new", "email": "owner@example.test", "password": "pw"}, None, 409
    for data in (None, {}, {"username": " "}, {"username": "x", "email": "x"}):
        yield "register missing fields " + str(data), "POST", "/register", data, None, 400
    yield "login", "POST", "/login", {"username": "owner", "password": "test-password"}, None, 200
    for data in (None, {}, {"username": "owner"}, {"username": "owner", "password": "wrong"}, {"username": "absent", "password": "pw"}):
        yield "login invalid " + str(data), "POST", "/login", data, None, 401 if data and "password" in data else 400
    yield "create unauthenticated", "POST", "/recipes", {}, None, 401
    yield "create invalid", "POST", "/recipes", {}, owner, 400
    recipe = {"title": "Toast", "ingredients": "bread"}
    yield "create", "POST", "/recipes", recipe, owner, 201
    yield "create duplicate", "POST", "/recipes", recipe, owner, 409
    yield "create private", "POST", "/recipes", {"title": "Secret", "ingredients": "salt", "is_public": False}, owner, 201
    yield "list anonymous", "GET", "/recipes", None, None, 200
    yield "list authenticated", "GET", "/recipes", None, other, 200
    yield "read public", "GET", "/recipes/1", None, "invalid", 200
    yield "read missing", "GET", "/recipes/999", None, None, 404
    for name, credential, code in (("missing", None, 401), ("invalid", "invalid", 401), ("expired", token(expired=True), 401), ("owner", owner, 200), ("other", other, 403), ("admin", admin, 403), ("bad identity", token("abc"), 401)):
        yield "read private " + name, "GET", "/recipes/2", None, credential, code
    yield "patch unauthenticated", "PATCH", "/recipes/1", {}, None, 401
    yield "patch forbidden", "PATCH", "/recipes/1", {}, other, 403
    yield "patch missing", "PATCH", "/recipes/999", {}, owner, 404
    yield "patch empty", "PATCH", "/recipes/1", {}, owner, 400
    yield "patch unknown", "PATCH", "/recipes/1", {"unknown": 1}, owner, 400
    yield "patch duplicate", "PATCH", "/recipes/1", {"title": "Secret"}, owner, 409
    yield "patch owner", "PATCH", "/recipes/1", {"instructions": "Toast it", "is_public": False}, owner, 200
    yield "patch admin", "PATCH", "/recipes/1", {"title": "Admin toast"}, admin, 200
    yield "delete unauthenticated", "DELETE", "/recipes/1", None, None, 401
    yield "delete forbidden", "DELETE", "/recipes/1", None, other, 403
    yield "delete owner", "DELETE", "/recipes/1", None, owner, 204
    yield "delete missing", "DELETE", "/recipes/1", None, owner, 404
    yield "delete admin", "DELETE", "/recipes/2", None, admin, 204
    yield "list empty", "GET", "/recipes", None, None, 200


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--capture", action="store_true")
    args = parser.parse_args()
    curl = shutil.which("curl.exe") or shutil.which("curl")
    if not curl:
        raise RuntimeError("curl is required")
    with tempfile.TemporaryDirectory(prefix="recipe-contract-") as temporary:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        env = dict(os.environ, DATABASE=str(Path(temporary) / "test.db"), JWT_SECRET=SECRET)
        server_code = ("from app import create_app; from werkzeug.serving import make_server; "
                       f"make_server('127.0.0.1', {port}, create_app('development')).serve_forever()")
        with open(Path(temporary) / "server.log", "w+") as log:
            # Bypass Windows' venv launcher so terminate() owns the server process.
            server_code = f"import sys; sys.path[:0] = {site.getsitepackages()!r}; " + server_code
            server = subprocess.Popen([sys._base_executable, "-c", server_code], cwd=args.root, env=env,
                                      stdout=log, stderr=log)
            try:
                for _ in range(100):
                    try:
                        with socket.create_connection(("127.0.0.1", port), timeout=.2):
                            break
                    except OSError:
                        if server.poll() is not None:
                            log.seek(0)
                            raise RuntimeError(log.read())
                        time.sleep(.05)
                else:
                    raise RuntimeError("Server did not start")
                results, commands = [], []

                def request(case, new=False):
                    name, method, path, data, credential, expected = case
                    command = [curl, "--silent", "--show-error", "--max-time", "10", "-X", method,
                               f"http://127.0.0.1:{port}{path}", "-w", "\n%{http_code}"]
                    display = f"curl -sS -X {method} http://127.0.0.1:5000{path} -w '\\n%{{http_code}}'"
                    if credential:
                        command += ["-H", "Authorization: Bearer " + credential]
                        display += " -H 'Authorization: Bearer <fixture-token>'"
                    if data is not None:
                        command += ["-H", "Content-Type: application/json", "--data-binary", "@-"]
                        display += " -H 'Content-Type: application/json' --data-raw '" + json.dumps(data) + "'"
                    response = subprocess.run(command, input=json.dumps(data) if data is not None else None,
                                              text=True, capture_output=True, check=True)
                    body, status = response.stdout.rsplit("\n", 1)
                    body = json.loads(body) if body else None
                    if isinstance(body, dict) and "token" in body:
                        claims = jwt.decode(body["token"], SECRET, algorithms=["HS256"])
                        assert 3500 <= claims["exp"] - time.time() <= 3600, claims
                        body["token"] = {"sub": claims["sub"], "role": claims["role"], "exp": "now + 3600s"}
                    assert int(status) == expected, (name, expected, status, body)
                    result = {"request": name, "method": method, "path": path, "status": int(status), "body": body}
                    if not new:
                        results.append(result)
                        commands.append(f"# {name}\n{display}")
                    print(f"{method} {path}: {status} {json.dumps(body)}")
                    return result

                for case in cases():
                    request(case)
                if args.capture:
                    BASELINE.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
                    (ROOT / "tests/curl_requests.md").write_text(
                        "# Curl contract requests\n\nRun `python tests/verify_contract.py` to execute these requests with fresh databases, "
                        "fixture tokens, and status/body comparisons. Tokens below are placeholders for the fixture JWTs "
                        "created by the runner (owner 1, other 2, admin 3, expired, or invalid).\n\n```sh\n" +
                        "\n\n".join(commands) + "\n\n# New endpoint\ncurl -sS http://127.0.0.1:5000/recipes/count -w '\\n%{http_code}'\n```\n",
                        encoding="utf-8")
                    print(f"Captured {len(results)} baseline requests")
                else:
                    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
                    assert len(baseline) == len(results)
                    failures = [{"expected": old, "actual": new} for old, new in zip(baseline, results) if old != new]
                    if failures:
                        raise AssertionError(json.dumps(failures, indent=2))
                    empty = request(("count empty", "GET", "/recipes/count", None, None, 200), new=True)
                    assert empty["body"] == {"count": 0}, empty
                    request(("count fixture", "POST", "/recipes", {"title": "Hidden", "ingredients": "salt", "is_public": False}, token(), 201), new=True)
                    populated = request(("count populated", "GET", "/recipes/count", None, None, 200), new=True)
                    assert populated["body"] == {"count": 1}, populated
                    summary = f"{len(results)}/{len(results)} existing requests passing; 2/2 new endpoint scenarios passing"
                    (ROOT / "tests/curl_output.txt").write_text(
                        "\n".join(f"{r['method']} {r['path']}: {r['status']} {json.dumps(r['body'])}" for r in results + [empty, populated]) + "\n" + summary + "\n",
                        encoding="utf-8")
                    print(summary)
            finally:
                server.terminate()
                server.wait(timeout=10)


if __name__ == "__main__":
    main()
