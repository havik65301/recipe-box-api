import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, call, patch

from app import create_app


class AsyncRecipeRouteTest(unittest.TestCase):
    def setUp(self):
        self.app = create_app("testing")
        self.client = self.app.test_client()

    def test_async_route_awaits_service_and_returns_response(self):
        http_client = AsyncMock()
        http_client.__aenter__.return_value = http_client
        http_client.get.side_effect = [
            SimpleNamespace(json=Mock(return_value={"name": "eggs"})),
            SimpleNamespace(json=Mock(return_value={"name": "milk"})),
        ]

        with patch(
            "app.services.recipe_service.httpx.AsyncClient",
            return_value=http_client,
        ) as async_client:
            response = self.client.get("/recipes/async-test")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {
            "eggs": {"name": "eggs"},
            "milk": {"name": "milk"},
        })
        async_client.assert_called_once_with(
            base_url=self.app.config["SLOW_SERVICE_URL"]
        )
        self.assertEqual(
            http_client.get.await_args_list,
            [call("/eggs"), call("/milk")],
        )


if __name__ == "__main__":
    unittest.main()
