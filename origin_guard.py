"""Authenticate the Cloudflare-to-origin hop before any application handlers."""
import os
import secrets

from starlette.responses import JSONResponse


class OriginGuard:
    def __init__(self, app, secret=None, required=None):
        self.app = app
        self.required = (os.getenv("CERAI_REQUIRE_CLOUDFLARE", "0") == "1"
                         if required is None else required)
        value = os.getenv("CERAI_ORIGIN_SECRET", "") if secret is None else secret
        if self.required and (len(value) < 43 or not value.isascii()):
            raise RuntimeError("Cloudflare origin protection requires a strong ASCII secret.")
        self.secret = value.encode("ascii")

    async def __call__(self, scope, receive, send):
        if not self.required or scope["type"] not in {"http", "websocket"}:
            return await self.app(scope, receive, send)

        # Railway health checks carry no Cloudflare header. Return only liveness,
        # never dispatch another route or allow other HTTP methods through here.
        if (scope["type"] == "http" and scope["path"] == "/health"
                and scope["method"] in {"GET", "HEAD"}):
            response = JSONResponse({"status": "ok"}, headers={"Cache-Control": "no-store"})
            return await response(scope, receive, send)

        header = b"x-cerai-origin-secret"
        supplied = [v for k, v in scope.get("headers", []) if k.lower() == header]
        if len(supplied) != 1 or not secrets.compare_digest(supplied[0], self.secret):
            if scope["type"] == "websocket":
                return await send({"type": "websocket.close", "code": 1008})
            response = JSONResponse(
                {"detail": "Direct origin access is not permitted."}, status_code=403,
                headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
            )
            return await response(scope, receive, send)

        # Never expose the hop credential to routes, report builders or logging.
        scope = dict(scope)
        scope["headers"] = [(k, v) for k, v in scope["headers"] if k.lower() != header]
        await self.app(scope, receive, send)
