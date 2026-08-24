import sqlite3
from pathlib import Path


# -----------------------------------------------------
# Database
# -----------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[2]

DB_PATH = BASE_DIR / "salla_tokens.db"


# -----------------------------------------------------
# Initialize database
# -----------------------------------------------------

def init_token_store():

    connection = sqlite3.connect(
        DB_PATH
    )

    cursor = connection.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS salla_tokens (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            access_token TEXT,
            refresh_token TEXT,
            expires_in INTEGER,
            scope TEXT,
            merchant_data TEXT
        )
        """
    )

    connection.commit()
    connection.close()


# -----------------------------------------------------
# Save token
# -----------------------------------------------------

def save_token(
    access_token: str,
    refresh_token: str | None,
    expires_in: int | None,
    scope: str | None,
    merchant_data: str | None,
):

    connection = sqlite3.connect(
        DB_PATH
    )

    cursor = connection.cursor()

    cursor.execute(
        """
        INSERT INTO salla_tokens (
            id,
            access_token,
            refresh_token,
            expires_in,
            scope,
            merchant_data
        )
        VALUES (1, ?, ?, ?, ?, ?)

        ON CONFLICT(id)
        DO UPDATE SET
            access_token = excluded.access_token,
            refresh_token = excluded.refresh_token,
            expires_in = excluded.expires_in,
            scope = excluded.scope,
            merchant_data = excluded.merchant_data
        """,
        (
            access_token,
            refresh_token,
            expires_in,
            scope,
            merchant_data,
        ),
    )

    connection.commit()
    connection.close()


# -----------------------------------------------------
# Load token
# -----------------------------------------------------

def load_token():

    connection = sqlite3.connect(
        DB_PATH
    )

    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT
            access_token,
            refresh_token,
            expires_in,
            scope,
            merchant_data
        FROM salla_tokens
        WHERE id = 1
        """
    )

    row = cursor.fetchone()

    connection.close()

    if not row:
        return None

    return {
        "access_token": row[0],
        "refresh_token": row[1],
        "expires_in": row[2],
        "scope": row[3],
        "merchant_data": row[4],
    }


# -----------------------------------------------------
# Delete token
# -----------------------------------------------------

def delete_token():

    connection = sqlite3.connect(
        DB_PATH
    )

    cursor = connection.cursor()

    cursor.execute(
        "DELETE FROM salla_tokens WHERE id = 1"
    )

    connection.commit()
    connection.close()