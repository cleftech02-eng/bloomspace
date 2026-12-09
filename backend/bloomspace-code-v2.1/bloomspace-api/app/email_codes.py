# Make, email and check the 6-digit verification code. Only a hash is stored.
import hashlib, secrets
from datetime import datetime, timedelta, timezone
import httpx
from fastapi import HTTPException
from app.config import settings

def _hash(code: str) -> str:
    return hashlib.sha256(code.encode()).hexdigest()

def send_code(db, email: str):
    code = f"{secrets.randbelow(10**6):06d}"           # random 6 digits
    expires = datetime.now(timezone.utc) + timedelta(minutes=10)
    db.execute("update verification_codes set used = true where email = %s", (email,))
    db.execute(
        "insert into verification_codes(email, code_hash, expires_at) values (%s, %s, %s)",
        (email, _hash(code), expires),
    )
    r = httpx.post(
        settings.brevo_url,
        headers={"api-key": settings.brevo_api_key},
        json={
            "sender": {"email": settings.mail_from, "name": "BloomSpace"},
            "to": [{"email": email}],
            "subject": "Your BloomSpace verification code",
            "htmlContent": f"<p>Your code is <b>{code}</b>. It expires in 10 minutes.</p>",
        },
        timeout=10,
    )
    if r.status_code >= 300:
        raise HTTPException(502, "Could not send the email. Please try again.")

def check_code(db, email: str, code: str) -> bool:
    row = db.execute(
        "select id, code_hash, expires_at, attempts from verification_codes "
        "where email = %s and used = false order by expires_at desc limit 1", (email,),
    ).fetchone()
    if row is None or row["expires_at"] < datetime.now(timezone.utc) or row["attempts"] >= 5:
        return False
    db.execute("update verification_codes set attempts = attempts + 1 where id = %s", (row["id"],))
    if not secrets.compare_digest(row["code_hash"], _hash(code)):
        return False
    db.execute("update verification_codes set used = true where id = %s", (row["id"],))
    return True
