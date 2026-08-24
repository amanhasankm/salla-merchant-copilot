import json
import os
import secrets
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import RedirectResponse

from app.services import salla_oauth
from app.services.salla_token_store import save_token


router = APIRouter(
    prefix="/auth/salla",
    tags=["Salla OAuth"],
)


# -----------------------------------------------------
# OAuth state storage
# -----------------------------------------------------

STATE_FILE = Path(
    __file__
).resolve().parents[2] / "salla_oauth_states.json"


def load_oauth_states() -> set[str]:

    try:

        if not STATE_FILE.exists():
            return set()

        with open(
            STATE_FILE,
            "r",
            encoding="utf-8",
        ) as file:

            data = json.load(file)

        if not isinstance(
            data,
            list,
        ):
            return set()

        return set(
            str(state)
            for state in data
        )

    except Exception as exc:

        print(
            "Failed to load OAuth states:",
            repr(exc),
        )

        return set()


def save_oauth_states(
    states: set[str],
) -> None:

    try:

        with open(
            STATE_FILE,
            "w",
            encoding="utf-8",
        ) as file:

            json.dump(
                list(states),
                file,
            )

    except Exception as exc:

        print(
            "Failed to save OAuth states:",
            repr(exc),
        )

        raise


def generate_and_store_state() -> str:

    state = secrets.token_urlsafe(
        32
    )

    states = load_oauth_states()

    states.add(
        state
    )

    save_oauth_states(
        states
    )

    return state


def consume_oauth_state(
    state: str,
) -> bool:

    states = load_oauth_states()

    if state not in states:
        return False

    states.remove(
        state
    )

    save_oauth_states(
        states
    )

    return True


# -----------------------------------------------------
# Start Salla OAuth
# -----------------------------------------------------

@router.get("/connect")
def connect_salla():

    state = generate_and_store_state()

    print(
        "Generated OAuth state:",
        state,
    )

    print(
        "OAuth state stored in:",
        STATE_FILE,
    )

    authorization_url = (
        salla_oauth.build_authorization_url(
            state
        )
    )

    print(
        "Salla authorization URL generated."
    )

    return RedirectResponse(
        url=authorization_url,
        status_code=307,
    )


# -----------------------------------------------------
# Salla OAuth callback
# -----------------------------------------------------

@router.get("/callback")
def salla_callback(
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
    error_description: str | None = None,
):

    print(
        "Salla installation callback received."
    )

    # -------------------------------------------------
    # Handle Salla authorization errors
    # -------------------------------------------------

    if error:

        raise HTTPException(
            status_code=400,
            detail=(
                f"Salla authorization failed: "
                f"{error}"
                + (
                    f" - {error_description}"
                    if error_description
                    else ""
                )
            ),
        )

    # -------------------------------------------------
    # Validate authorization code
    # -------------------------------------------------

    if not code:

        raise HTTPException(
            status_code=400,
            detail="Missing Salla authorization code.",
        )

    # -------------------------------------------------
    # Validate OAuth state
    # -------------------------------------------------

    if not state:

        raise HTTPException(
            status_code=400,
            detail="Missing OAuth state.",
        )

    print(
        "Received OAuth state:",
        state,
    )

    print(
        "Checking persisted OAuth state..."
    )

    if not consume_oauth_state(
        state
    ):

        print(
            "OAuth state was not found."
        )

        raise HTTPException(
            status_code=400,
            detail="Invalid OAuth state.",
        )

    print(
        "OAuth state validated successfully."
    )

    # -------------------------------------------------
    # Exchange authorization code
    # -------------------------------------------------

    print(
        "Exchanging Salla authorization code..."
    )

    try:

        token = (
            salla_oauth.exchange_code_for_token(
                code
            )
        )

        print(
            "Salla token exchange successful."
        )

    except Exception as exc:

        print(
            "Salla token exchange failed:",
            repr(exc),
        )

        raise HTTPException(
            status_code=400,
            detail=(
                f"Salla token exchange failed: "
                f"{str(exc)}"
            ),
        )

    # -------------------------------------------------
    # Validate token response
    # -------------------------------------------------

    if not token:

        raise HTTPException(
            status_code=400,
            detail=(
                "Salla returned an empty token response."
            ),
        )

    access_token = token.get(
        "access_token"
    )

    refresh_token = token.get(
        "refresh_token"
    )

    expires_in = token.get(
        "expires_in"
    )

    scope = token.get(
        "scope"
    )

    # -------------------------------------------------
    # Validate access token
    # -------------------------------------------------

    if not access_token:

        raise HTTPException(
            status_code=400,
            detail=(
                "Salla token response did not "
                "contain an access token."
            ),
        )

    # -------------------------------------------------
    # Merchant data
    # -------------------------------------------------

    merchant_data = (
        token.get(
            "merchant"
        )
        or token.get(
            "merchant_data"
        )
    )

    if merchant_data is None:

        merchant_data = ""

    elif not isinstance(
        merchant_data,
        str,
    ):

        merchant_data = json.dumps(
            merchant_data,
            ensure_ascii=False,
        )

    # -------------------------------------------------
    # Save token permanently
    # -------------------------------------------------

    print(
        "Saving Salla token..."
    )

    try:

        save_token(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=expires_in,
            scope=scope,
            merchant_data=merchant_data,
        )

        print(
            "TOKEN SAVED SUCCESSFULLY"
        )

    except Exception as exc:

        print(
            "TOKEN SAVE FAILED:",
            repr(exc),
        )

        raise HTTPException(
            status_code=500,
            detail=(
                f"Failed to save Salla token: "
                f"{str(exc)}"
            ),
        )

    # -------------------------------------------------
    # Update in-memory token
    # -------------------------------------------------

    print(
    "CURRENT SALLA TOKEN UPDATED:",
    bool(
        salla_oauth.CURRENT_SALLA_TOKEN
    ),
    )

    print(
        "CURRENT TOKEN UPDATED"
    )

    # -------------------------------------------------
    # Success logging
    # -------------------------------------------------

    print(
        "Salla token saved successfully."
    )

    print(
        "Has access token:",
        bool(access_token),
    )

    print(
        "Has refresh token:",
        bool(refresh_token),
    )

    print(
        "Expires in:",
        expires_in,
    )

    print(
        "Scope:",
        scope,
    )

    # -------------------------------------------------
    # Return success
    # -------------------------------------------------

    return {
        "success": True,

        "message": (
            "Salla store connected successfully."
        ),

        "has_access_token": bool(
            access_token
        ),

        "has_refresh_token": bool(
            refresh_token
        ),

        "expires_in": expires_in,

        "scope": scope,
    }