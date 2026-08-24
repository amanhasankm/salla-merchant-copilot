import json
import os
import secrets
from urllib.parse import urlencode

import requests
from dotenv import load_dotenv

from app.services.salla_token_store import (
    init_token_store,
    save_token,
    load_token,
)


# -----------------------------------------------------
# Load environment
# -----------------------------------------------------

load_dotenv()


# -----------------------------------------------------
# Salla URLs
# -----------------------------------------------------

SALLA_AUTH_URL = (
    "https://accounts.salla.sa/oauth2/auth"
)

SALLA_TOKEN_URL = (
    "https://accounts.salla.sa/oauth2/token"
)

SALLA_USER_INFO_URL = (
    "https://accounts.salla.sa/oauth2/user/info"
)

SALLA_API_BASE_URL = (
    "https://api.salla.dev/admin/v2"
)


# -----------------------------------------------------
# Environment
# -----------------------------------------------------

CLIENT_ID = os.getenv(
    "SALLA_CLIENT_ID"
)

CLIENT_SECRET = os.getenv(
    "SALLA_CLIENT_SECRET"
)

REDIRECT_URI = os.getenv(
    "SALLA_REDIRECT_URI"
)

SCOPES = os.getenv(
    "SALLA_SCOPES",
    "products.read orders.read orders.read_write offline_access",
)


# -----------------------------------------------------
# Current Salla connection
# -----------------------------------------------------

CURRENT_SALLA_TOKEN = None

CURRENT_SALLA_REFRESH_TOKEN = None

CURRENT_SALLA_TOKEN_EXPIRES_IN = None

CURRENT_SALLA_SCOPE = None

CURRENT_SALLA_MERCHANT = None


# -----------------------------------------------------
# Initialize token database
# -----------------------------------------------------

init_token_store()


# -----------------------------------------------------
# Load saved connection
# -----------------------------------------------------

_saved_token = load_token()

if _saved_token:

    CURRENT_SALLA_TOKEN = (
        _saved_token.get(
            "access_token"
        )
    )

    CURRENT_SALLA_REFRESH_TOKEN = (
        _saved_token.get(
            "refresh_token"
        )
    )

    CURRENT_SALLA_TOKEN_EXPIRES_IN = (
        _saved_token.get(
            "expires_in"
        )
    )

    CURRENT_SALLA_SCOPE = (
        _saved_token.get(
            "scope"
        )
    )

    merchant_data = (
        _saved_token.get(
            "merchant_data"
        )
    )

    if merchant_data:

        try:

            if isinstance(
                merchant_data,
                str,
            ):

                CURRENT_SALLA_MERCHANT = (
                    json.loads(
                        merchant_data
                    )
                )

            elif isinstance(
                merchant_data,
                dict,
            ):

                CURRENT_SALLA_MERCHANT = (
                    merchant_data
                )

        except Exception:

            CURRENT_SALLA_MERCHANT = None

    print(
        "Existing Salla connection loaded."
    )

else:

    print(
        "No saved Salla connection found."
    )


# -----------------------------------------------------
# Validate Salla configuration
# -----------------------------------------------------

def validate_salla_config():

    missing = []

    if not CLIENT_ID:

        missing.append(
            "SALLA_CLIENT_ID"
        )

    if not CLIENT_SECRET:

        missing.append(
            "SALLA_CLIENT_SECRET"
        )

    if not REDIRECT_URI:

        missing.append(
            "SALLA_REDIRECT_URI"
        )

    if missing:

        raise RuntimeError(
            "Missing Salla environment variables: "
            + ", ".join(
                missing
            )
        )


# -----------------------------------------------------
# Generate OAuth state
# -----------------------------------------------------

def generate_state() -> str:

    return secrets.token_urlsafe(
        32
    )


# -----------------------------------------------------
# Build authorization URL
# -----------------------------------------------------

def build_authorization_url(
    state: str,
) -> str:

    validate_salla_config()

    params = {
        "client_id": CLIENT_ID,
        "response_type": "code",
        "redirect_uri": REDIRECT_URI,
        "scope": SCOPES,
        "state": state,
    }

    return (
        f"{SALLA_AUTH_URL}?"
        f"{urlencode(params)}"
    )


# -----------------------------------------------------
# Exchange authorization code for token
# -----------------------------------------------------

def exchange_code_for_token(
    code: str,
) -> dict:

    validate_salla_config()

    if not code:

        raise ValueError(
            "Salla authorization code is missing."
        )

    data = {
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "grant_type": "authorization_code",
        "code": code,
        "scope": "offline_access",
        "redirect_uri": REDIRECT_URI,
    }

    print(
        "Exchanging Salla authorization code..."
    )

    print(
        "Redirect URI:",
        REDIRECT_URI,
    )

    print(
        "Client ID present:",
        bool(CLIENT_ID),
    )

    print(
        "Client Secret present:",
        bool(CLIENT_SECRET),
    )

    response = requests.post(
        SALLA_TOKEN_URL,
        data=data,
        headers={
            "Content-Type": (
                "application/x-www-form-urlencoded"
            ),
            "Accept": "application/json",
        },
        timeout=30,
    )

    if not response.ok:

        print(
            "Salla token endpoint status:",
            response.status_code,
        )

        print(
            "Salla token endpoint response:",
            response.text,
        )

        raise RuntimeError(
            "Salla token exchange failed: "
            f"HTTP {response.status_code} - "
            f"{response.text}"
        )

    token_data = response.json()

    print(
        "Salla token exchange successful."
    )

    global CURRENT_SALLA_TOKEN
    global CURRENT_SALLA_REFRESH_TOKEN
    global CURRENT_SALLA_TOKEN_EXPIRES_IN
    global CURRENT_SALLA_SCOPE

    CURRENT_SALLA_TOKEN = (
        token_data.get(
            "access_token"
        )
    )

    CURRENT_SALLA_REFRESH_TOKEN = (
        token_data.get(
            "refresh_token"
        )
    )

    CURRENT_SALLA_TOKEN_EXPIRES_IN = (
        token_data.get(
            "expires_in"
        )
    )

    CURRENT_SALLA_SCOPE = (
        token_data.get(
            "scope"
        )
    )

    # IMPORTANT:
    # Return the complete token response.
    # The OAuth callback needs this dictionary
    # to persist the connection.
    return token_data


# -----------------------------------------------------
# Refresh Salla access token
# -----------------------------------------------------

def refresh_salla_token() -> dict:

    validate_salla_config()

    global CURRENT_SALLA_TOKEN
    global CURRENT_SALLA_REFRESH_TOKEN
    global CURRENT_SALLA_TOKEN_EXPIRES_IN
    global CURRENT_SALLA_SCOPE

    if not CURRENT_SALLA_REFRESH_TOKEN:

        raise RuntimeError(
            "No Salla refresh token is available."
        )

    print(
        "Refreshing Salla access token..."
    )

    old_refresh_token = (
        CURRENT_SALLA_REFRESH_TOKEN
    )

    data = {
        "grant_type": "refresh_token",
        "refresh_token": old_refresh_token,
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
    }

    response = requests.post(
        SALLA_TOKEN_URL,
        data=data,
        headers={
            "Content-Type": (
                "application/x-www-form-urlencoded"
            ),
            "Accept": "application/json",
        },
        timeout=30,
    )

    if not response.ok:

        print(
            "Salla refresh status:",
            response.status_code,
        )

        print(
            "Salla refresh response:",
            response.text,
        )

        raise RuntimeError(
            "Salla token refresh failed: "
            f"HTTP {response.status_code} - "
            f"{response.text}"
        )

    token_data = response.json()

    new_access_token = (
        token_data.get(
            "access_token"
        )
    )

    new_refresh_token = (
        token_data.get(
            "refresh_token"
        )
    )

    if not new_access_token:

        raise RuntimeError(
            "Salla did not return "
            "a new access token."
        )

    # Some OAuth providers rotate refresh
    # tokens. If Salla does not return a
    # replacement, retain the current one.
    if not new_refresh_token:

        new_refresh_token = (
            old_refresh_token
        )

    CURRENT_SALLA_TOKEN = (
        new_access_token
    )

    CURRENT_SALLA_REFRESH_TOKEN = (
        new_refresh_token
    )

    CURRENT_SALLA_TOKEN_EXPIRES_IN = (
        token_data.get(
            "expires_in"
        )
    )

    CURRENT_SALLA_SCOPE = (
        token_data.get(
            "scope"
        )
        or CURRENT_SALLA_SCOPE
    )

    # -------------------------------------------------
    # Persist refreshed token
    # -------------------------------------------------

    save_token(
        access_token=(
            CURRENT_SALLA_TOKEN
        ),
        refresh_token=(
            CURRENT_SALLA_REFRESH_TOKEN
        ),
        expires_in=(
            CURRENT_SALLA_TOKEN_EXPIRES_IN
        ),
        scope=(
            CURRENT_SALLA_SCOPE
        ),
        merchant_data=(
            json.dumps(
                CURRENT_SALLA_MERCHANT,
                ensure_ascii=False,
            )
            if CURRENT_SALLA_MERCHANT
            else None
        ),
    )

    print(
        "Salla access token refreshed "
        "and saved successfully."
    )

    return token_data


# -----------------------------------------------------
# Get merchant information
# -----------------------------------------------------

def get_user_info(
    access_token: str,
) -> dict:

    if not access_token:

        raise ValueError(
            "Salla access token is missing."
        )

    headers = {
        "Authorization": (
            f"Bearer {access_token}"
        ),
        "Accept": "application/json",
    }

    response = requests.get(
        SALLA_USER_INFO_URL,
        headers=headers,
        timeout=30,
    )

    if not response.ok:

        print(
            "Salla user info status:",
            response.status_code,
        )

        print(
            "Salla user info response:",
            response.text,
        )

        raise RuntimeError(
            "Salla user info request failed: "
            f"HTTP {response.status_code} - "
            f"{response.text}"
        )

    merchant_data = (
        response.json()
    )

    global CURRENT_SALLA_MERCHANT

    CURRENT_SALLA_MERCHANT = (
        merchant_data
    )

    # -------------------------------------------------
    # Persist merchant information
    # -------------------------------------------------

    save_token(
        access_token=(
            CURRENT_SALLA_TOKEN
        ),
        refresh_token=(
            CURRENT_SALLA_REFRESH_TOKEN
        ),
        expires_in=(
            CURRENT_SALLA_TOKEN_EXPIRES_IN
        ),
        scope=(
            CURRENT_SALLA_SCOPE
        ),
        merchant_data=json.dumps(
            merchant_data,
            ensure_ascii=False,
        ),
    )

    print(
        "Salla merchant information saved."
    )

    return merchant_data


# -----------------------------------------------------
# Generic Salla GET
# -----------------------------------------------------

def salla_get(
    endpoint: str,
    access_token: str,
    params: dict | None = None,
) -> dict:

    if not access_token:

        raise ValueError(
            "Salla access token is missing."
        )

    def make_request(
        token: str,
    ):

        url = (
            f"{SALLA_API_BASE_URL}"
            f"{endpoint}"
        )

        headers = {
            "Authorization": (
                f"Bearer {token}"
            ),
            "Accept": "application/json",
        }

        return requests.get(
            url,
            headers=headers,
            params=params,
            timeout=30,
        )

    # -------------------------------------------------
    # First request
    # -------------------------------------------------

    response = make_request(
        access_token
    )

    # -------------------------------------------------
    # Successful request
    # -------------------------------------------------

    if response.ok:

        return response.json()

    # -------------------------------------------------
    # Access token expired / invalid
    # -------------------------------------------------

    if response.status_code == 401:

        print(
            "Salla access token rejected."
        )

        print(
            "Attempting token refresh..."
        )

        try:

            token_data = (
                refresh_salla_token()
            )

        except Exception as error:

            raise RuntimeError(
                "Salla access token expired "
                "and refresh failed: "
                f"{error}"
            )

        new_access_token = (
            token_data.get(
                "access_token"
            )
        )

        if not new_access_token:

            raise RuntimeError(
                "Salla refresh succeeded "
                "but no access token was returned."
            )

        # -------------------------------------------------
        # Retry exactly once
        # -------------------------------------------------

        print(
            "Retrying Salla API request "
            "with refreshed token..."
        )

        retry_response = make_request(
            new_access_token
        )

        if retry_response.ok:

            return retry_response.json()

        raise RuntimeError(
            "Salla API request failed after "
            "token refresh: "
            f"HTTP {retry_response.status_code} - "
            f"{retry_response.text}"
        )

    # -------------------------------------------------
    # Other API errors
    # -------------------------------------------------

    print(
        "Salla API status:",
        response.status_code,
    )

    print(
        "Salla API response:",
        response.text,
    )

    raise RuntimeError(
        "Salla API request failed: "
        f"HTTP {response.status_code} - "
        f"{response.text}"
    )