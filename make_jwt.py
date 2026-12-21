import os, jwt
from datetime import datetime, timedelta

secret = os.environ["JWT_SECRET"]
payload = {"sub": "user-123", "exp": datetime.utcnow() + timedelta(hours=1)}
token = jwt.encode(payload, secret, algorithm="HS256")
print(token)
