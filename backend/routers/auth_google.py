import os
from fastapi import APIRouter, HTTPException
from fastapi.responses import RedirectResponse
import requests as http_requests

# ============================================================
# Hermes - Google Auth Router
# OAuth2 flow for Gmail login
# Requires GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in .env
# ============================================================

router = APIRouter()

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/userinfo.profile",
    "openid"
]

REDIRECT_URI = "http://localhost:8000/auth/google/callback"

from backend.routers.auth import token_store


def _get_client_id():
    client_id = os.getenv("GOOGLE_CLIENT_ID", "")
    if not client_id:
        raise HTTPException(status_code=500, detail="GOOGLE_CLIENT_ID not set in .env. See README for setup instructions.")
    return client_id

def _get_client_secret():
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET", "")
    if not client_secret:
        raise HTTPException(status_code=500, detail="GOOGLE_CLIENT_SECRET not set in .env. See README for setup instructions.")
    return client_secret


@router.get("/login")
async def google_login():
    """Redirects user to Google OAuth consent screen."""
    try:
        from google_auth_oauthlib.flow import Flow
    except ImportError:
        raise HTTPException(status_code=500, detail="Google auth library not installed. Run: pip install google-auth-oauthlib google-api-python-client")

    flow = Flow.from_client_config(
        {
            "web": {
                "client_id":     _get_client_id(),
                "client_secret": _get_client_secret(),
                "auth_uri":      "https://accounts.google.com/o/oauth2/auth",
                "token_uri":     "https://oauth2.googleapis.com/token",
                "redirect_uris": [REDIRECT_URI],
            }
        },
        scopes=SCOPES
    )
    flow.redirect_uri = REDIRECT_URI
    auth_url, state = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent"
    )
    return RedirectResponse(url=auth_url)


@router.get("/callback")
async def google_callback(code: str = None, error: str = None):
    """Handles Google OAuth callback and stores tokens."""
    if error:
        raise HTTPException(status_code=401, detail=f"Google login failed: {error}")
    if not code:
        raise HTTPException(status_code=400, detail="No authorization code received")

    from google_auth_oauthlib.flow import Flow

    flow = Flow.from_client_config(
        {
            "web": {
                "client_id":     _get_client_id(),
                "client_secret": _get_client_secret(),
                "auth_uri":      "https://accounts.google.com/o/oauth2/auth",
                "token_uri":     "https://oauth2.googleapis.com/token",
                "redirect_uris": [REDIRECT_URI],
            }
        },
        scopes=SCOPES
    )
    flow.redirect_uri = REDIRECT_URI
    flow.fetch_token(code=code)

    credentials = flow.credentials
    token_store["access_token"]          = credentials.token
    token_store["refresh_token"]         = credentials.refresh_token
    token_store["google_client_id"]      = _get_client_id()
    token_store["google_client_secret"]  = _get_client_secret()
    token_store["provider"]              = "google"

    user_info_resp = http_requests.get(
        "https://www.googleapis.com/oauth2/v2/userinfo",
        headers={"Authorization": f"Bearer {credentials.token}"}
    )
    if user_info_resp.status_code == 200:
        user_info = user_info_resp.json()
        token_store["email"] = user_info.get("email", "")
        token_store["name"]  = user_info.get("name", "")

    return RedirectResponse(url="http://localhost:5173/dashboard")
