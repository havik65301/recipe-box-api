import hmac
import os

from flask import Flask, request

def create_app():
    app = Flask(__name__)
    
    

    @app.get("/health")
    def health():
        return {"status": "ok", "service": "recipes"}

    @app.post("/recipes")
    def create_recipe():
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return {"error": "missing user token"}, 401

        token = auth_header.removeprefix("Bearer ").strip()
        if not token:
            return {"error": "missing user token"}, 401

        from app.services.auth_service import AuthError, decode_token

        try:
            decode_token(token)
        except AuthError:
            return {"error": "invalid user token"}, 401

        internal_token = request.headers.get("X-Internal-Token", "")
        if not internal_token:
            return {"error": "missing internal token"}, 401

        expected_internal_token = os.getenv("INTERNAL_SERVICE_TOKEN", "")
        if not hmac.compare_digest(
            internal_token.encode("utf-8"),
            expected_internal_token.encode("utf-8"),
        ):
            return {"error": "invalid internal token"}, 401

        return {"ok": "true"}, 200

    return app