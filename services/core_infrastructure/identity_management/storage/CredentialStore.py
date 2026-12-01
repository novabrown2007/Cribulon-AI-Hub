
import base64
import json
import os
import tempfile
import threading

from datetime import datetime, timezone
from pathlib import Path

from ..IdentityExceptions import (
    CredentialStoreError,
    CredentialNotFoundError,
    CredentialCreationError,
    CredentialUpdateError,
    CredentialDeletionError,
    CredentialIntegrityError
)


class CredentialStore:
    """
    Encrypted, file-based credential storage.

    The entire vault is encrypted using AES-256-GCM.
    """

    FILE_HEADER = b"CRIBULONVAULT1"
    VAULT_VERSION = 1

    def __init__(self, file_path, encryption_provider):
        if encryption_provider is None:
            raise ValueError("Encryption provider is required.")

        self.file_path = Path(file_path)
        self.encryption_provider = encryption_provider
        self._lock = threading.RLock()

    @staticmethod
    def _now():
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _validate_identity_id(identity_id):
        import uuid

        try:
            parsed = uuid.UUID(identity_id)

            if parsed.version != 4:
                raise ValueError

            if str(parsed) != identity_id:
                raise ValueError

        except (ValueError, TypeError, AttributeError):
            raise CredentialStoreError(
                "A valid UUID4 identity ID is required."
            )

    @staticmethod
    def _validate_name(name):
        if not isinstance(name, str) or not name.strip():
            raise CredentialStoreError(
                "Credential name must be a non-empty string."
            )

        if len(name) > 200:
            raise CredentialStoreError(
                "Credential name cannot exceed 200 characters."
            )

        return name.strip()

    def _empty_vault(self):
        return {
            "version": self.VAULT_VERSION,
            "credentials": {}
        }

    def _read_vault(self):
        if not self.file_path.exists():
            return self._empty_vault()

        try:
            encrypted_file = self.file_path.read_bytes()

        except OSError as exc:
            raise CredentialStoreError(
                "Could not read credential vault."
            ) from exc

        minimum_size = (
            len(self.FILE_HEADER)
            + 12
            + 16
        )

        if len(encrypted_file) < minimum_size:
            raise CredentialIntegrityError(
                "Credential vault is incomplete or corrupted."
            )

        if not encrypted_file.startswith(self.FILE_HEADER):
            raise CredentialIntegrityError(
                "Credential vault format is invalid."
            )

        offset = len(self.FILE_HEADER)

        nonce = encrypted_file[
            offset:offset + 12
        ]

        ciphertext = encrypted_file[offset + 12:]

        plaintext = self.encryption_provider.decrypt(
            nonce,
            ciphertext
        )

        try:
            vault = json.loads(plaintext.decode("utf-8"))

        except Exception as exc:
            raise CredentialIntegrityError(
                "Credential vault contents are invalid."
            ) from exc

        if (
            not isinstance(vault, dict)
            or vault.get("version") != self.VAULT_VERSION
            or not isinstance(vault.get("credentials"), dict)
        ):
            raise CredentialIntegrityError(
                "Credential vault structure is invalid."
            )

        return vault

    def _write_vault(self, vault):
        self.file_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        try:
            plaintext = json.dumps(
                vault,
                separators=(",", ":"),
                sort_keys=True
            ).encode("utf-8")

            nonce, ciphertext = self.encryption_provider.encrypt(
                plaintext
            )

            encrypted_file = (
                self.FILE_HEADER
                + nonce
                + ciphertext
            )

            temporary_path = None

            try:
                with tempfile.NamedTemporaryFile(
                    mode="wb",
                    dir=self.file_path.parent,
                    prefix=f".{self.file_path.name}.",
                    suffix=".tmp",
                    delete=False
                ) as temporary_file:

                    temporary_path = Path(temporary_file.name)

                    temporary_file.write(encrypted_file)
                    temporary_file.flush()
                    os.fsync(temporary_file.fileno())

                try:
                    os.chmod(temporary_path, 0o600)
                except OSError:
                    pass

                os.replace(
                    temporary_path,
                    self.file_path
                )

                temporary_path = None

            finally:
                if temporary_path is not None:
                    try:
                        temporary_path.unlink(missing_ok=True)
                    except OSError:
                        pass

            try:
                os.chmod(self.file_path, 0o600)
            except OSError:
                pass

        except CredentialStoreError:
            raise

        except Exception as exc:
            raise CredentialStoreError(
                "Could not save credential vault."
            ) from exc

    def store_credential(
        self,
        identity_id,
        credential_name,
        credential_value,
        credential_type="secret",
        metadata=None
    ):
        self._validate_identity_id(identity_id)

        credential_name = self._validate_name(
            credential_name
        )

        if not isinstance(credential_value, str):
            raise CredentialCreationError(
                "Credential value must be a string."
            )

        if not isinstance(credential_type, str) or not credential_type.strip():
            raise CredentialCreationError(
                "Credential type must be a non-empty string."
            )

        if metadata is None:
            metadata = {}

        if not isinstance(metadata, dict):
            raise CredentialCreationError(
                "Credential metadata must be a dictionary."
            )

        with self._lock:
            try:
                vault = self._read_vault()

                identity_credentials = vault["credentials"].setdefault(
                    identity_id,
                    {}
                )

                if credential_name in identity_credentials:
                    raise CredentialCreationError(
                        "Credential already exists."
                    )

                identity_credentials[credential_name] = {
                    "credential_name": credential_name,
                    "credential_type": credential_type.strip(),
                    "credential_value": credential_value,
                    "created_at": self._now(),
                    "updated_at": self._now(),
                    "metadata": metadata
                }

                self._write_vault(vault)

                return True

            except CredentialCreationError:
                raise

            except Exception as exc:
                raise CredentialCreationError(
                    "Could not store credential."
                ) from exc

    def retrieve_credential(self, identity_id, credential_name):
        self._validate_identity_id(identity_id)

        credential_name = self._validate_name(
            credential_name
        )

        with self._lock:
            vault = self._read_vault()

            credential = vault["credentials"].get(
                identity_id,
                {}
            ).get(credential_name)

            if credential is None:
                raise CredentialNotFoundError(
                    "Credential does not exist."
                )

            return dict(credential)

    def update_credential(
        self,
        identity_id,
        credential_name,
        credential_value=None,
        credential_type=None,
        metadata=None
    ):
        self._validate_identity_id(identity_id)

        credential_name = self._validate_name(
            credential_name
        )

        with self._lock:
            try:
                vault = self._read_vault()

                credential = vault["credentials"].get(
                    identity_id,
                    {}
                ).get(credential_name)

                if credential is None:
                    raise CredentialNotFoundError(
                        "Credential does not exist."
                    )

                if credential_value is not None:
                    if not isinstance(credential_value, str):
                        raise CredentialUpdateError(
                            "Credential value must be a string."
                        )

                    credential["credential_value"] = credential_value

                if credential_type is not None:
                    if not isinstance(credential_type, str) or not credential_type.strip():
                        raise CredentialUpdateError(
                            "Credential type must be a non-empty string."
                        )

                    credential["credential_type"] = credential_type.strip()

                if metadata is not None:
                    if not isinstance(metadata, dict):
                        raise CredentialUpdateError(
                            "Credential metadata must be a dictionary."
                        )

                    credential["metadata"] = metadata

                credential["updated_at"] = self._now()

                self._write_vault(vault)

                return True

            except CredentialNotFoundError:
                raise

            except CredentialUpdateError:
                raise

            except Exception as exc:
                raise CredentialUpdateError(
                    "Could not update credential."
                ) from exc

    def delete_credential(self, identity_id, credential_name):
        self._validate_identity_id(identity_id)

        credential_name = self._validate_name(
            credential_name
        )

        with self._lock:
            try:
                vault = self._read_vault()

                identity_credentials = vault["credentials"].get(
                    identity_id,
                    {}
                )

                if credential_name not in identity_credentials:
                    raise CredentialNotFoundError(
                        "Credential does not exist."
                    )

                del identity_credentials[credential_name]

                if not identity_credentials:
                    vault["credentials"].pop(identity_id, None)

                self._write_vault(vault)

                return True

            except CredentialNotFoundError:
                raise

            except Exception as exc:
                raise CredentialDeletionError(
                    "Could not delete credential."
                ) from exc

    def credential_exists(self, identity_id, credential_name):
        self._validate_identity_id(identity_id)

        credential_name = self._validate_name(
            credential_name
        )

        with self._lock:
            vault = self._read_vault()

            return credential_name in vault["credentials"].get(
                identity_id,
                {}
            )

    def list_credentials(self, identity_id):
        """
        Return credential metadata without exposing secret values.
        """

        self._validate_identity_id(identity_id)

        with self._lock:
            vault = self._read_vault()

            credentials = vault["credentials"].get(
                identity_id,
                {}
            )

            return [
                {
                    "credential_name": credential["credential_name"],
                    "credential_type": credential["credential_type"],
                    "created_at": credential["created_at"],
                    "updated_at": credential["updated_at"],
                    "metadata": credential["metadata"]
                }
                for credential in credentials.values()
            ]

    def delete_identity_credentials(self, identity_id):
        """
        Delete every credential belonging to an identity.
        """

        self._validate_identity_id(identity_id)

        with self._lock:
            try:
                vault = self._read_vault()

                if identity_id not in vault["credentials"]:
                    return False

                del vault["credentials"][identity_id]

                self._write_vault(vault)

                return True

            except Exception as exc:
                raise CredentialDeletionError(
                    "Could not delete identity credentials."
                ) from exc
