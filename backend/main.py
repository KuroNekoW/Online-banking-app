from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.api.admin import router as admin_router
from app.api.auth import router as auth_router
from app.api.customer import router as customer_router
from app.api.transfers import router as transfers_router
from app.core.config import get_settings


settings = get_settings()


class SecurityHeadersMiddleware:
    """
    Add defensive HTTP response headers to the banking API.

    The API returns sensitive account and transaction information,
    so responses should not be stored in browser or proxy caches.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(
        self,
        scope: Scope,
        receive: Receive,
        send: Send,
    ) -> None:

        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_with_security_headers(
            message: Message,
        ) -> None:

            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)

                # Prevent MIME type sniffing.
                headers["X-Content-Type-Options"] = "nosniff"

                # Prevent the API response from being framed.
                headers["X-Frame-Options"] = "DENY"

                # Avoid sending sensitive URL information
                # to other websites.
                headers["Referrer-Policy"] = "no-referrer"

                # Disable unnecessary browser permissions.
                headers["Permissions-Policy"] = (
                    "camera=(), "
                    "microphone=(), "
                    "geolocation=(), "
                    "payment=(), "
                    "usb=()"
                )

                # Prevent caching of banking data.
                headers["Cache-Control"] = "no-store, private"
                headers["Pragma"] = "no-cache"
                headers["Expires"] = "0"

                # Prevent unnecessary cross-domain policies.
                headers["X-Permitted-Cross-Domain-Policies"] = "none"

                # Keep FastAPI Swagger and ReDoc operational.
                # They require scripts and styles to display documentation.
                content_type = headers.get("content-type", "").lower()

                if "text/html" in content_type:
                    headers["Content-Security-Policy"] = (
                        "frame-ancestors 'none'; "
                        "base-uri 'self'; "
                        "object-src 'none';"
                    )
                else:
                    headers["Content-Security-Policy"] = (
                        "default-src 'none'; "
                        "frame-ancestors 'none'; "
                        "base-uri 'none'; "
                        "form-action 'none'; "
                        "object-src 'none';"
                    )

            await send(message)

        await self.app(
            scope,
            receive,
            send_with_security_headers,
        )


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
)


# ============================================================
# API ROUTERS
# ============================================================

app.include_router(auth_router)
app.include_router(customer_router)
app.include_router(transfers_router)
app.include_router(admin_router)


# ============================================================
# HEALTH CHECK
# ============================================================

@app.get("/health", tags=["system"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}


# ============================================================
# CORS CONFIGURATION
# ============================================================

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# SECURITY HEADERS
# ============================================================

app.add_middleware(SecurityHeadersMiddleware)