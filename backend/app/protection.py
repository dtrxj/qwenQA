import os
from collections import OrderedDict, deque
from threading import Lock
from time import monotonic
from urllib.parse import urlsplit

from starlette.datastructures import Headers, MutableHeaders
from starlette.exceptions import HTTPException
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from .files import MAX_FILE

JSON_BODY_LIMIT = 1024 * 1024
UPLOAD_BODY_LIMIT = MAX_FILE + 64 * 1024
AUTH_ATTEMPTS = 12
AUTH_WINDOW = 60
AUTH_PATHS = {"/api/auth/login", "/api/auth/register"}
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Content-Security-Policy": "frame-ancestors 'none'",
    "Referrer-Policy": "same-origin",
}
PUBLIC_CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data: blob:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
)


def public_origin() -> str | None:
    configured = os.getenv("APP_PUBLIC_ORIGIN", "").strip()
    if not configured:
        return None
    origin = urlsplit(configured)
    if origin.scheme != "https" or not origin.hostname or origin.username or origin.password or (
        origin.path not in ("", "/") or origin.query or origin.fragment
    ):
        raise RuntimeError("APP_PUBLIC_ORIGIN 必须是 HTTPS 来源地址，例如 https://qwenqa.example.com。")
    host = f"[{origin.hostname}]" if ":" in origin.hostname else origin.hostname
    port = f":{origin.port}" if origin.port not in (None, 443) else ""
    return f"https://{host}{port}"


class AuthLimit:
    def __init__(self):
        self.entries: OrderedDict[tuple[str, str], deque[float]] = OrderedDict()
        self.lock = Lock()

    def allowed(self, client: str, path: str) -> bool:
        now = monotonic()
        key = (client, path)
        with self.lock:
            attempts = self.entries.setdefault(key, deque())
            self.entries.move_to_end(key)
            if len(self.entries) > 4096:
                self.entries.popitem(last=False)
            while attempts and now - attempts[0] >= AUTH_WINDOW:
                attempts.popleft()
            if len(attempts) >= AUTH_ATTEMPTS:
                return False
            attempts.append(now)
            return True


class RequestProtection:
    def __init__(self, app: ASGIApp, origin: str | None):
        self.app = app
        self.origin = origin
        self.limit = AuthLimit()

    async def __call__(self, scope: Scope, receive: Receive, send: Send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        path = scope["path"]
        is_api = path.startswith("/api/")

        async def send_headers(message: Message):
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                for key, value in SECURITY_HEADERS.items():
                    headers.setdefault(key, value)
                if self.origin:
                    headers["Content-Security-Policy"] = PUBLIC_CSP
                if is_api:
                    headers.setdefault("Cache-Control", "no-store")
            await send(message)

        async def reject(status: int, detail: str, headers: dict[str, str] | None = None):
            await JSONResponse({"detail": detail}, status_code=status, headers=headers)(scope, receive, send_headers)

        if not is_api or scope["method"] in {"GET", "HEAD", "OPTIONS"}:
            return await self.app(scope, receive, send_headers)

        request = Request(scope)
        headers = Headers(scope=scope)
        origin = headers.get("origin")
        allowed_origin = self.origin or f"{request.url.scheme}://{request.url.netloc}"
        if (origin and origin != allowed_origin) or headers.get("sec-fetch-site") in {"cross-site", "same-site"}:
            return await reject(403, "请求来源与应用地址不一致。")

        multipart = headers.get("content-type", "").lower().startswith("multipart/form-data")
        limit = UPLOAD_BODY_LIMIT if multipart else JSON_BODY_LIMIT
        error_detail = "请求内容过大，请拆分文件或需求后再上传。"
        length = headers.get("content-length")
        if length:
            try:
                length = int(length)
            except ValueError:
                return await reject(400, "请求长度格式无效。")
            if length < 0:
                return await reject(400, "请求长度格式无效。")
            if length > limit:
                return await reject(413, error_detail)

        if path in AUTH_PATHS and not self.limit.allowed(request.client.host if request.client else "unknown", path):
            return await reject(429, "操作过于频繁，请稍后再试。", {"Retry-After": str(AUTH_WINDOW)})

        received = 0

        async def receive_bounded():
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > limit:
                    raise HTTPException(413, error_detail)
            return message

        await self.app(scope, receive_bounded, send_headers)
