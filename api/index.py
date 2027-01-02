from __future__ import annotations

import sys
from pathlib import Path
from urllib.parse import parse_qs

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from main import app as _fastapi_app  # noqa: E402


class VercelPathFixMiddleware:
    def __init__(self, asgi_app):
        self.asgi_app = asgi_app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            qs = parse_qs(scope.get("query_string", b"").decode("utf-8"))
            if "__path" in qs:
                sub = qs["__path"][0].lstrip("/")
                scope["path"] = f"/api/{sub}"
                scope["raw_path"] = scope["path"].encode("utf-8")
        await self.asgi_app(scope, receive, send)


app = VercelPathFixMiddleware(_fastapi_app)

