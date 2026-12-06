from uuid import uuid4

from app import create_app

app = create_app("testing")
client = app.test_client()

# Unique credentials let this script be run more than once.
username = f"test_user_{uuid4().hex}"
credentials = {"username": username, "password": "test-password"}

register_response = client.post(
    "/register",
    json={**credentials, "email": f"{username}@example.com"},
)
print("Register:", register_response.status_code, register_response.get_json())

login_response = client.post("/login", json=credentials)
print("Login:", login_response.status_code, login_response.get_json())
