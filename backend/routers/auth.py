from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
import msal
import requests
import threading

# ============================================================
# Hermes - Auth Router (Device Code Flow)
# No Azure app registration needed.
# Uses Microsoft's public client ID — same as VS Code / Azure CLI.
# Works with MFA and org-restricted accounts like SAIC.
# ============================================================

router = APIRouter()

# Microsoft's well-known public client ID
# This is the Microsoft Office public app — it already has Mail.Read permission
# and works with any Microsoft/Office365 account without registration
MICROSOFT_CLIENT_ID = "d3590ed6-52b3-4102-aeff-aad2292ab01c"
SCOPES = [
    "https://graph.microsoft.com/Mail.Read",
    "https://graph.microsoft.com/Mail.ReadWrite"
]
GRAPH_API_BASE = "https://graph.microsoft.com/v1.0"

# In-memory session store
token_store   = {}
_msal_app     = None
_device_flow  = None  # holds the active device flow state


def _get_msal_app():
    """Creates MSAL public client app lazily."""
    global _msal_app
    if _msal_app is None:
        _msal_app = msal.PublicClientApplication(
            client_id=MICROSOFT_CLIENT_ID,
            authority="https://login.microsoftonline.com/728ac41d-52a3-4e8c-b431-b300a7a7ee8b"
        )
    return _msal_app


# ── Step 1: Start device code flow ───────────────────────────

@router.get("/devicecode/start")
async def start_device_code():
    """
    Starts the device code flow.
    Returns a user_code and verification_uri for the user to visit.
    """
    global _device_flow
    app         = _get_msal_app()
    _device_flow = app.initiate_device_flow(scopes=SCOPES)

    if "user_code" not in _device_flow:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to start device flow: {_device_flow.get('error_description', 'Unknown error')}"
        )

    return {
        "user_code":        _device_flow["user_code"],
        "verification_uri": _device_flow["verification_uri"],
        "message":          _device_flow["message"],
        "expires_in":       _device_flow.get("expires_in", 900)
    }


# ── Step 2: Poll for token ────────────────────────────────────

@router.get("/devicecode/poll")
async def poll_device_code():
    """
    Polls Microsoft to see if the user has completed login.
    Returns authenticated=true and user info when done.
    Call this every 5 seconds after showing the user_code.
    """
    global _device_flow

    if not _device_flow:
        raise HTTPException(status_code=400, detail="No active device flow. Call /auth/devicecode/start first.")

    app    = _get_msal_app()
    result = app.acquire_token_by_device_flow(_device_flow, timeout=1)

    if "access_token" in result:
        token_store["access_token"]  = result["access_token"]
        token_store["refresh_token"] = result.get("refresh_token", "")

        # Fetch user profile from Graph API
        user_info = _get_user_info(result["access_token"])
        token_store["email"]       = user_info.get("mail") or user_info.get("userPrincipalName", "")
        token_store["name"]        = user_info.get("displayName", "")

        _device_flow = None  # clear flow
        return {
            "authenticated": True,
            "email":         token_store["email"],
            "name":          token_store["name"]
        }

    # Still waiting — check error code
    error = result.get("error", "")
    if error == "authorization_pending":
        return {"authenticated": False, "status": "pending"}
    elif error == "authorization_declined":
        _device_flow = None
        raise HTTPException(status_code=401, detail="User declined authorization.")
    elif error == "expired_token":
        _device_flow = None
        raise HTTPException(status_code=401, detail="Device code expired. Please try again.")
    else:
        return {"authenticated": False, "status": "pending"}


# ── Logout ────────────────────────────────────────────────────

@router.post("/logout")
async def logout():
    """Clears the stored token."""
    token_store.clear()
    return {"message": "Logged out successfully"}


# ── Status ────────────────────────────────────────────────────

@router.get("/status")
async def auth_status():
    """Check if user is currently authenticated."""
    is_authenticated = "access_token" in token_store
    return {
        "authenticated": is_authenticated,
        "email":         token_store.get("email") if is_authenticated else None,
        "name":          token_store.get("name")  if is_authenticated else None
    }


# ── Helper ────────────────────────────────────────────────────

def _get_user_info(access_token: str) -> dict:
    """Fetches the logged-in user's profile from Microsoft Graph."""
    try:
        resp = requests.get(
            f"{GRAPH_API_BASE}/me",
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=10
        )
        if resp.status_code == 200:
            return resp.json()
    except Exception as e:
        print(f"Failed to fetch user info: {e}")
    return {}


@router.get("/mock-login")
async def mock_login():
    """DEV ONLY: Injects a fake session to preview the UI without real credentials."""
    token_store["access_token"] = "mock_token_for_ui_preview"
    token_store["email"]        = "ana.bulloch@saic.com"
    token_store["name"]         = "Ana Bulloch"
    return {"authenticated": True, "email": "ana.bulloch@saic.com", "name": "Ana Bulloch"}
