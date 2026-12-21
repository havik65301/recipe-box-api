import os
import unittest

os.environ["JWT_SECRET"] = "isolated-refactor-test-secret-only"
os.environ["INTERNAL_SERVICE_TOKEN"] = "isolated-internal-test-token"

import jwt
from recipes import create_app


class RecipesMiniAppAuthChecks(unittest.TestCase):
    def setUp(self):
        self.client = create_app().test_client()

    def test_create_recipe_requires_bearer_token(self):
        for headers in ({}, {"Authorization": "Basic token"}, {"Authorization": "Bearer "}):
            response = self.client.post("/recipes", headers=headers)
            self.assertEqual(
                (response.status_code, response.json),
                (401, {"error": "missing user token"}),
            )

    def test_create_recipe_rejects_invalid_jwt(self):
        response = self.client.post(
            "/recipes",
            headers={"Authorization": "Bearer invalid"},
        )
        self.assertEqual(
            (response.status_code, response.json),
            (401, {"error": "invalid user token"}),
        )

    def test_create_recipe_accepts_valid_jwt(self):
        token = jwt.encode({"sub": "1"}, os.environ["JWT_SECRET"], algorithm="HS256")
        response = self.client.post(
            "/recipes",
            headers={
                "Authorization": f"Bearer {token}",
                "X-Internal-Token": os.environ["INTERNAL_SERVICE_TOKEN"],
            },
        )
        self.assertEqual((response.status_code, response.json), (200, {"ok": "true"}))

    def test_create_recipe_requires_internal_token_after_valid_jwt(self):
        token = jwt.encode({"sub": "1"}, os.environ["JWT_SECRET"], algorithm="HS256")
        response = self.client.post("/recipes", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(
            (response.status_code, response.json),
            (401, {"error": "missing internal token"}),
        )

    def test_create_recipe_rejects_invalid_internal_token(self):
        token = jwt.encode({"sub": "1"}, os.environ["JWT_SECRET"], algorithm="HS256")
        response = self.client.post(
            "/recipes",
            headers={
                "Authorization": f"Bearer {token}",
                "X-Internal-Token": "wrong-token",
            },
        )
        self.assertEqual(
            (response.status_code, response.json),
            (401, {"error": "invalid internal token"}),
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
