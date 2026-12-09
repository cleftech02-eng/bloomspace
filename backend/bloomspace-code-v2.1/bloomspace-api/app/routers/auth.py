import psycopg
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Response
from app.config import settings
from app.db import get_db
from app.email_codes import check_code, send_code
from app.rules import next_monday_wat, rating_from_events, stars_from_rating
from app.google_auth import verify_google_token
from app.services import sync
from app.schemas import EmailIn, GoogleIn, LoginIn, SignupIn, VerifyIn
from app.security import check_password, get_current_user, hash_password, make_token

router = APIRouter(tags=["auth"])

def _set_login_cookie(response: Response, user_id: str):
    response.set_cookie(
        "token", make_token(user_id), httponly=True, samesite="lax",
        secure=settings.cookie_secure, max_age=7 * 24 * 3600,
    )

def use_invite_code(db, raw_code: str):
    """One statement checks the code AND uses one seat (no race between two sign-ups)."""
    used = db.execute(
        """update invite_codes set uses = uses + 1
           where code = %s and uses < max_uses
           and (expires_at is null or expires_at > now())
           returning code""",
        (raw_code.strip().upper(),),             # case-insensitive
    ).fetchone()
    if used is None:
        raise HTTPException(400, "Invalid or used-up invite code")

@router.post("/auth/signup", status_code=201)
def signup(data: SignupIn, db=Depends(get_db)):
    """Steps 1-2: details + invite code. Creates an UNVERIFIED user and emails a code."""
    email = data.email.lower()
    try:
        with db.transaction():                        # both steps succeed, or neither does
            use_invite_code(db, data.invite_code)
            db.execute(
                "insert into users(full_name, email, password_hash, track) values (%s, %s, %s, %s)",
                (data.full_name, email, hash_password(data.password), data.track.value),
            )
    except psycopg.errors.UniqueViolation:
        raise HTTPException(409, "That email is already registered")
    send_code(db, email)
    return {"message": "Verification code sent", "email": email}   # no login cookie yet

@router.post("/auth/google")
def google_signin(data: GoogleIn, db=Depends(get_db)):
    """Google sign-up / sign-in. Google proves the email; we STILL email our own code."""
    info = verify_google_token(data.id_token)         # the server checks the token, not the browser
    email = info["email"].lower()
    user = db.execute("select id, google_id from users where email = %s", (email,)).fetchone()
    if user is None:                                  # first time: needs track + invite code
        if data.track is None or not data.invite_code:
            raise HTTPException(400, "Choose a track and enter an invite code to sign up")
        with db.transaction():
            use_invite_code(db, data.invite_code)
            db.execute(
                "insert into users(full_name, email, google_id, track) values (%s, %s, %s, %s)",
                (info.get("name") or email, email, info["sub"], data.track.value),
            )
    elif user["google_id"] is None:                   # same verified email: link the accounts
        db.execute("update users set google_id = %s where id = %s", (info["sub"], user["id"]))
    send_code(db, email)
    return {"message": "Verification code sent", "email": email}

@router.post("/auth/send-code")
def resend_code(data: EmailIn, db=Depends(get_db)):
    send_code(db, data.email.lower())                 # TODO later: rate limit this route
    return {"message": "Verification code sent"}

@router.post("/auth/verify-code")
def verify_code(data: VerifyIn, response: Response, db=Depends(get_db)):
    """Step 3: right code -> email verified, login cookie set, 3-month cycle created."""
    email = data.email.lower()
    if not check_code(db, email, data.code.strip()):
        raise HTTPException(400, "Wrong or expired code")
    user = db.execute(
        "update users set email_verified = true where email = %s "
        "returning id, full_name, email, track", (email,),
    ).fetchone()
    if user is None:
        raise HTTPException(404, "Account not found")
    start = next_monday_wat(datetime.now(timezone.utc))   # first task opens next Monday
    db.execute(
        "insert into cycles(user_id, start_monday) values (%s, %s) on conflict do nothing",
        (user["id"], start),
    )
    _set_login_cookie(response, str(user["id"]))
    return user

@router.post("/auth/login")
def login(data: LoginIn, response: Response, db=Depends(get_db)):
    user = db.execute(
        "select id, full_name, email, track, password_hash, email_verified "
        "from users where email = %s", (data.email.lower(),),
    ).fetchone()
    if (user is None or user["password_hash"] is None
            or not check_password(data.password, user["password_hash"])):
        raise HTTPException(401, "Wrong email or password")   # same message on purpose
    if not user["email_verified"]:
        raise HTTPException(403, "Please verify your email first")
    _set_login_cookie(response, str(user["id"]))
    user.pop("password_hash")
    return user

@router.post("/auth/logout", status_code=204)
def logout(response: Response):
    response.delete_cookie("token")

@router.get("/me")
def me(user=Depends(get_current_user), db=Depends(get_db)):
    sync(db, user["id"])        # score due attempts and record missed weeks before we add up the rating
    rows = db.execute(
        "select delta from reliability_events where user_id = %s order by created_at",
        (user["id"],),
    ).fetchall()
    rating = rating_from_events([r["delta"] for r in rows])
    return {**user, "reliability": rating, "reliability_stars": stars_from_rating(rating)}
