"""Civtech Multiservices Company corporate website.

FastAPI backend with security headers, CSRF protection, honeypot
anti-spam, IP rate limiting, strict Pydantic validation and HTML
stripping on every form input.
"""

import json
import logging
import os
import re
import secrets
import smtplib
import ssl
from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path
from typing import Literal

import bleach
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field, field_validator
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
from starlette.concurrency import run_in_threadpool
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.httpsredirect import HTTPSRedirectMiddleware

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

IS_VERCEL = bool(os.getenv("VERCEL"))
# On Vercel the site is public by definition, so default to production
# (docs off, no silent inquiry storage) even if no env vars are set yet.
ENVIRONMENT = os.getenv(
    "ENVIRONMENT", "production" if IS_VERCEL else "development"
).lower()
IS_PRODUCTION = ENVIRONMENT == "production"
# Vercel already forces HTTPS at the edge; redirecting again inside the
# function can loop behind its proxy, so only honour FORCE_HTTPS off Vercel.
FORCE_HTTPS = (
    os.getenv("FORCE_HTTPS", "false").lower() == "true" and not IS_VERCEL
)
SECRET_KEY = os.getenv("SECRET_KEY", "")
if IS_PRODUCTION and (not SECRET_KEY or SECRET_KEY.startswith("change-me")):
    # Nothing in the app signs data with SECRET_KEY yet, so a missing one
    # must never take the whole public site down; warn instead of crashing.
    logging.getLogger("civtech").warning(
        "SECRET_KEY is not set; set a long random value in the server "
        "environment variables."
    )

COMPANY_EMAIL = "civtechmultiservicescompany@gmail.com"
logger = logging.getLogger("civtech.contact")

app = FastAPI(
    title="Civtech Multiservices Company",
    # API docs are disabled in production to minimise exposed surface.
    docs_url=None if IS_PRODUCTION else "/docs",
    redoc_url=None if IS_PRODUCTION else "/redoc",
    openapi_url=None if IS_PRODUCTION else "/openapi.json",
)

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")

CSP = (
    "default-src 'self'; "
    "base-uri 'self'; "
    "object-src 'none'; "
    "frame-ancestors 'none'; "
    "form-action 'self'; "
    "img-src 'self' data: https://www.google.com https://maps.gstatic.com; "
    "script-src 'self' https://cdn.tailwindcss.com; "
    "style-src 'self' 'unsafe-inline'; "
    "font-src 'self' data:; "
    "connect-src 'self'; "
    "frame-src https://www.google.com https://maps.google.com"
)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        response = await call_next(request)
        response.headers["Content-Security-Policy"] = CSP
        response.headers["Strict-Transport-Security"] = (
            "max-age=31536000; includeSubDomains"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=(), payment=()"
        )
        response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
        return response


app.add_middleware(SecurityHeadersMiddleware)
if FORCE_HTTPS:
    app.add_middleware(HTTPSRedirectMiddleware)


def clean_text(value: str) -> str:
    """Strip all HTML/script markup and normalise whitespace."""
    stripped = bleach.clean(value, tags=[], attributes={}, strip=True)
    return re.sub(r"\s+", " ", stripped).strip()


class ContactIn(BaseModel):
    name: str = Field(min_length=2, max_length=80, pattern=r"^[A-Za-z][A-Za-z .'-]*$")
    phone: str = Field(min_length=7, max_length=20, pattern=r"^\+?[0-9][0-9\s\-()]*$")
    email: str = Field(
        min_length=5,
        max_length=120,
        pattern=r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$",
    )
    service: Literal["Digital/GMB/Web", "Civil Engineering", "UAE/Qatar Real Estate"]
    message: str = Field(min_length=10, max_length=2000)
    csrf_token: str = Field(min_length=20, max_length=200)
    website: str = Field(default="", max_length=200)  # honeypot, must stay empty

    @field_validator("name", "phone", "email", "message", mode="before")
    @classmethod
    def _clean(cls, value):
        if isinstance(value, str):
            return clean_text(value)
        return value


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    csrf_token = secrets.token_urlsafe(32)
    response = templates.TemplateResponse(
        request, "index.html", {"csrf_token": csrf_token}
    )
    response.set_cookie(
        "csrf_token",
        csrf_token,
        httponly=True,
        samesite="lax",
        secure=FORCE_HTTPS or IS_VERCEL,
        max_age=3600,
        path="/",
    )
    return response


@app.get("/health")
async def health():
    return {"status": "ok"}


def _smtp_settings() -> dict:
    """Gmail-ready SMTP settings.

    Defaults match the company Gmail account, so the only secret that
    must be configured is a Gmail App Password (SMTP_PASSWORD) in the
    server environment variables. Google shows App Passwords with
    spaces; they are stripped here so either form works.
    """
    password = os.getenv("SMTP_PASSWORD") or os.getenv("GMAIL_APP_PASSWORD", "")
    return {
        "host": os.getenv("SMTP_HOST", "smtp.gmail.com"),
        "port": int(os.getenv("SMTP_PORT", "587")),
        "user": os.getenv("SMTP_USER", COMPANY_EMAIL),
        "password": password.replace(" ", ""),
        "from_addr": os.getenv("SMTP_FROM_EMAIL", os.getenv("SMTP_USER", COMPANY_EMAIL)),
        "to_addr": os.getenv("CONTACT_TO_EMAIL", COMPANY_EMAIL),
    }


def _send_email(payload: ContactIn) -> None:
    cfg = _smtp_settings()
    msg = EmailMessage()
    msg["Subject"] = f"New website inquiry: {payload.service}"
    msg["From"] = cfg["from_addr"]
    msg["To"] = cfg["to_addr"]
    msg["Reply-To"] = payload.email
    msg.set_content(
        f"Name: {payload.name}\n"
        f"Phone/WhatsApp: {payload.phone}\n"
        f"Email: {payload.email}\n"
        f"Service: {payload.service}\n\n"
        f"Message:\n{payload.message}\n"
    )

    context = ssl.create_default_context()
    if cfg["port"] == 465:
        with smtplib.SMTP_SSL(cfg["host"], cfg["port"], context=context, timeout=20) as server:
            server.login(cfg["user"], cfg["password"])
            server.send_message(msg)
    else:
        with smtplib.SMTP(cfg["host"], cfg["port"], timeout=20) as server:
            server.ehlo()
            server.starttls(context=context)
            server.ehlo()
            server.login(cfg["user"], cfg["password"])
            server.send_message(msg)


def _store_inquiry(payload: ContactIn) -> None:
    data_dir = BASE_DIR / "data"
    data_dir.mkdir(exist_ok=True)
    record = {
        "received_at": datetime.now(timezone.utc).isoformat(),
        "name": payload.name,
        "phone": payload.phone,
        "email": payload.email,
        "service": payload.service,
        "message": payload.message,
    }
    with (data_dir / "inquiries.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")


@app.post("/api/contact")
@limiter.limit("5/minute")
async def contact(request: Request, payload: ContactIn):
    if payload.website:  # honeypot filled -> automated spam
        raise HTTPException(status_code=400, detail="Invalid submission.")

    cookie_token = request.cookies.get("csrf_token", "")
    if not cookie_token or not secrets.compare_digest(cookie_token, payload.csrf_token):
        raise HTTPException(status_code=403, detail="Invalid or expired form token.")

    if _smtp_settings()["password"]:
        try:
            await run_in_threadpool(_send_email, payload)
        except Exception:
            logger.exception("Contact form email delivery failed")
            try:
                await run_in_threadpool(_store_inquiry, payload)
            except Exception:
                logger.exception("Contact form backup storage failed")
            raise HTTPException(
                status_code=502,
                detail="We could not send your message right now. Please contact us on WhatsApp.",
            )
    elif IS_PRODUCTION:
        # Never silently drop an inquiry: without a Gmail App Password
        # configured on the server, tell the visitor to use WhatsApp.
        logger.error("SMTP_PASSWORD is not configured; contact email cannot be sent")
        raise HTTPException(
            status_code=503,
            detail="Email is temporarily unavailable. Please contact us on WhatsApp.",
        )
    else:
        # Local fallback so the form works before SMTP is configured.
        # Serverless filesystems are read-only, so a failed store must
        # still give the visitor the WhatsApp fallback, not a bare 500.
        try:
            await run_in_threadpool(_store_inquiry, payload)
        except Exception:
            logger.exception("Contact form local storage failed")
            raise HTTPException(
                status_code=503,
                detail="Email is temporarily unavailable. Please contact us on WhatsApp.",
            )

    return JSONResponse(
        {"ok": True, "message": "Thank you. Your inquiry has been received."}
    )
