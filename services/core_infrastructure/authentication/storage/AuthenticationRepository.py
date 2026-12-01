
from ..AuthenticationExceptions import AuthenticationRepositoryError


class AuthenticationRepository:
    """
    Persistent SQLite storage for authentication data.
    """

    def __init__(self, database_manager):
        self.database_manager = database_manager
        self._initialize_tables()

    def _execute(self, query, parameters=()):
        try:
            return self.database_manager.execute(query, parameters)
        except Exception as exc:
            raise AuthenticationRepositoryError(
                "Authentication database operation failed."
            ) from exc

    def _fetch_one(self, query, parameters=()):
        try:
            return self.database_manager.fetch_one(query, parameters)
        except Exception as exc:
            raise AuthenticationRepositoryError(
                "Authentication database read failed."
            ) from exc

    def _fetch_all(self, query, parameters=()):
        try:
            return self.database_manager.fetch_all(query, parameters)
        except Exception as exc:
            raise AuthenticationRepositoryError(
                "Authentication database read failed."
            ) from exc

    def _initialize_tables(self):
        self._execute("""
            CREATE TABLE IF NOT EXISTS authentication_credentials (
                identity_id TEXT PRIMARY KEY,
                password_hash TEXT NOT NULL,
                failed_attempts INTEGER NOT NULL DEFAULT 0,
                locked_until TEXT,
                password_changed_at TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        self._execute("""
            CREATE TABLE IF NOT EXISTS authentication_sessions (
                session_id TEXT PRIMARY KEY,
                identity_id TEXT NOT NULL,
                token_hash TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                last_activity_at TEXT NOT NULL,
                revoked_at TEXT,
                FOREIGN KEY(identity_id)
                    REFERENCES authentication_credentials(identity_id)
                    ON DELETE CASCADE
            )
        """)

        self._execute("""
            CREATE INDEX IF NOT EXISTS idx_auth_sessions_identity
            ON authentication_sessions(identity_id)
        """)

        self._execute("""
            CREATE TABLE IF NOT EXISTS authentication_password_resets (
                reset_id TEXT PRIMARY KEY,
                identity_id TEXT NOT NULL,
                token_hash TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                used_at TEXT,
                FOREIGN KEY(identity_id)
                    REFERENCES authentication_credentials(identity_id)
                    ON DELETE CASCADE
            )
        """)

        self._execute("""
            CREATE INDEX IF NOT EXISTS idx_auth_reset_identity
            ON authentication_password_resets(identity_id)
        """)

    def create_credentials(self, identity_id, password_hash, timestamp):
        self._execute("""
            INSERT INTO authentication_credentials (
                identity_id,
                password_hash,
                failed_attempts,
                locked_until,
                password_changed_at,
                created_at,
                updated_at
            )
            VALUES (?, ?, 0, NULL, ?, ?, ?)
        """, (
            identity_id,
            password_hash,
            timestamp,
            timestamp,
            timestamp
        ))

    def get_credentials(self, identity_id):
        return self._fetch_one("""
            SELECT *
            FROM authentication_credentials
            WHERE identity_id = ?
        """, (identity_id,))

    def update_password(self, identity_id, password_hash, timestamp):
        self._execute("""
            UPDATE authentication_credentials
            SET password_hash = ?,
                password_changed_at = ?,
                updated_at = ?,
                failed_attempts = 0,
                locked_until = NULL
            WHERE identity_id = ?
        """, (
            password_hash,
            timestamp,
            timestamp,
            identity_id
        ))

    def record_failed_attempt(self, identity_id, failed_attempts, locked_until, timestamp):
        self._execute("""
            UPDATE authentication_credentials
            SET failed_attempts = ?,
                locked_until = ?,
                updated_at = ?
            WHERE identity_id = ?
        """, (
            failed_attempts,
            locked_until,
            timestamp,
            identity_id
        ))

    def reset_failed_attempts(self, identity_id, timestamp):
        self._execute("""
            UPDATE authentication_credentials
            SET failed_attempts = 0,
                locked_until = NULL,
                updated_at = ?
            WHERE identity_id = ?
        """, (timestamp, identity_id))

    def create_session(
        self,
        session_id,
        identity_id,
        token_hash,
        created_at,
        expires_at
    ):
        self._execute("""
            INSERT INTO authentication_sessions (
                session_id,
                identity_id,
                token_hash,
                created_at,
                expires_at,
                last_activity_at,
                revoked_at
            )
            VALUES (?, ?, ?, ?, ?, ?, NULL)
        """, (
            session_id,
            identity_id,
            token_hash,
            created_at,
            expires_at,
            created_at
        ))

    def get_session_by_token_hash(self, token_hash):
        return self._fetch_one("""
            SELECT *
            FROM authentication_sessions
            WHERE token_hash = ?
        """, (token_hash,))

    def get_session(self, session_id):
        return self._fetch_one("""
            SELECT *
            FROM authentication_sessions
            WHERE session_id = ?
        """, (session_id,))

    def update_session_activity(self, session_id, timestamp):
        self._execute("""
            UPDATE authentication_sessions
            SET last_activity_at = ?
            WHERE session_id = ?
              AND revoked_at IS NULL
        """, (timestamp, session_id))

    def revoke_session(self, session_id, timestamp):
        self._execute("""
            UPDATE authentication_sessions
            SET revoked_at = ?
            WHERE session_id = ?
              AND revoked_at IS NULL
        """, (timestamp, session_id))

    def revoke_all_sessions(self, identity_id, timestamp):
        self._execute("""
            UPDATE authentication_sessions
            SET revoked_at = ?
            WHERE identity_id = ?
              AND revoked_at IS NULL
        """, (timestamp, identity_id))

    def list_sessions(self, identity_id):
        return self._fetch_all("""
            SELECT *
            FROM authentication_sessions
            WHERE identity_id = ?
            ORDER BY created_at DESC
        """, (identity_id,))

    def create_password_reset(
        self,
        reset_id,
        identity_id,
        token_hash,
        created_at,
        expires_at
    ):
        self._execute("""
            INSERT INTO authentication_password_resets (
                reset_id,
                identity_id,
                token_hash,
                created_at,
                expires_at,
                used_at
            )
            VALUES (?, ?, ?, ?, ?, NULL)
        """, (
            reset_id,
            identity_id,
            token_hash,
            created_at,
            expires_at
        ))

    def get_password_reset(self, token_hash):
        return self._fetch_one("""
            SELECT *
            FROM authentication_password_resets
            WHERE token_hash = ?
        """, (token_hash,))

    def mark_password_reset_used(self, reset_id, timestamp):
        self._execute("""
            UPDATE authentication_password_resets
            SET used_at = ?
            WHERE reset_id = ?
              AND used_at IS NULL
        """, (timestamp, reset_id))

    def invalidate_password_resets(self, identity_id, timestamp):
        self._execute("""
            UPDATE authentication_password_resets
            SET used_at = ?
            WHERE identity_id = ?
              AND used_at IS NULL
        """, (timestamp, identity_id))
