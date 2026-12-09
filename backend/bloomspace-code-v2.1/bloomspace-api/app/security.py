# Passwords and login tokens.
from datetime import datetime, timedelta, timezone
import bcrypt
import jwt
from fastapi import Cookie, Depends, HTTPException
from app.config import settings
from app.db import get_db

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

def check_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode(), hashed.encode())

def make_token(user_id: str) -> str:
    expires = datetime.now(timezone.utc) + timedelta(days=7)
    return jwt.encode({"sub": user_id, "exp": expires}, settings.jwt_secret, algorithm="HS256")

def get_current_user(token: str | None = Cookie(default=None), db=Depends(get_db)):
    """Use as a dependency on any route that needs a signed-in, verified user."""
    if token is None:
        raise HTTPException(401, "Not signed in")
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(401, "Session expired, please log in again")
    user = db.execute(
        "select id, full_name, email, track, email_verified from users where id = %s",
        (payload["sub"],),
    ).fetchone()
    if user is None or not user["email_verified"]:
        raise HTTPException(401, "Account not found or email not verified")
    return user
