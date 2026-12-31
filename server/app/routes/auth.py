"""Login, logout and the current user's own profile."""

from __future__ import annotations

import math

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse

from .. import security, services
from ..db import write_tx
from ..schemas import MeUpdateIn
from ..security import SESSION_COOKIE, CurrentUser, get_db, get_settings, optional_user

router = APIRouter()

# Verified against when the email is unknown so response time does not reveal
# which addresses exist.
_DUMMY_HASH = security.hash_password("not-a-real-password")


def render(request: Request, template: str, context: dict, status_code: int = 200):
    return request.app.state.templates.TemplateResponse(request, template, context, status_code=status_code)


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    return forwarded.split(",")[0].strip() or (request.client.host if request.client else "")


def _redirect_after_login(request: Request, user_id: int, conn) -> RedirectResponse:
    settings = get_settings(request)
    token = security.create_session(
        conn, user_id, settings.session_days, _client_ip(request), request.headers.get("user-agent", "")
    )
    response = RedirectResponse("/", status_code=303)
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=settings.session_days * 86400,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/",
    )
    return response


@router.get("/login")
def login_form(request: Request, conn=Depends(get_db), user: CurrentUser | None = Depends(optional_user)):
    if user:
        return RedirectResponse("/", status_code=303)
    return render(request, "login.html", {"error": None, "email": "", "open_registration": get_settings(request).open_registration})


@router.post("/login")
def login_submit(
    request: Request,
    email: str = Form(""),
    password: str = Form(""),
    conn=Depends(get_db),
):
    settings = get_settings(request)
    email = email.strip().lower()
    key = f"{email}|{_client_ip(request)}"
    locked = security.locked_for(conn, key)
    if locked:
        return render(
            request,
            "login.html",
            {"error": f"Troppi tentativi: riprova tra {math.ceil(locked / 60)} min.", "email": email, "open_registration": settings.open_registration},
            status_code=429,
        )
    row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    valid = security.verify_password(password, row["password_hash"]) if row else security.verify_password(password, _DUMMY_HASH)
    if row is None or not valid or row["disabled"]:
        with write_tx(conn):
            security.register_failure(conn, key)
        return render(
            request,
            "login.html",
            {"error": "Email o password non validi.", "email": email, "open_registration": settings.open_registration},
            status_code=401,
        )
    with write_tx(conn):
        security.clear_failures(conn, key)
    return _redirect_after_login(request, row["id"], conn)


@router.post("/logout")
def logout(request: Request, conn=Depends(get_db)):
    with write_tx(conn):
        security.delete_session(conn, request.cookies.get(SESSION_COOKIE))
    response = RedirectResponse("/login", status_code=303)
    response.delete_cookie(SESSION_COOKIE, path="/")
    return response


@router.get("/api/v1/me")
def me(user: CurrentUser = Depends(security.current_user), conn=Depends(get_db)):
    return {
        "id": user.id,
        "email": user.email,
        "name": user.name,
        "is_admin": user.is_admin,
        "telegram_chat_id": user.telegram_chat_id,
        "boats": services.boat_summaries(conn, user),
    }


@router.put("/api/v1/me")
def update_me(body: MeUpdateIn, user: CurrentUser = Depends(security.current_user), conn=Depends(get_db)):
    if body.new_password:
        row = conn.execute("SELECT password_hash FROM users WHERE id = ?", (user.id,)).fetchone()
        if not body.current_password or not security.verify_password(body.current_password, row["password_hash"]):
            raise HTTPException(400, "Password attuale errata")
    try:
        services.update_user(conn, user.id, body.name, body.telegram_chat_id, body.new_password)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    return {"ok": True}
