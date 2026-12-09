# Checks a Google sign-in token on the server. Never trust the browser's word for who someone is.
from fastapi import HTTPException
from google.auth.exceptions import TransportError
from google.auth.transport import requests as g_requests
from google.oauth2 import id_token
from app.config import settings

def verify_google_token(token: str) -> dict:
    """Returns Google's claims (email, name, sub). Raises 401 if the token is not valid."""
    try:
        info = id_token.verify_oauth2_token(token, g_requests.Request(), settings.google_client_id)
    except TransportError:                            # we could not reach Google
        raise HTTPException(503, "Could not reach Google. Try again.")
    except ValueError:                                # bad signature, expired, wrong client id
        raise HTTPException(401, "Invalid Google sign-in")
    if not info.get("email_verified"):
        raise HTTPException(401, "Your Google email is not verified")
    return info
