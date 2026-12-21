"""Groq API key in the macOS Keychain (via `keyring`). Never written to a file."""

import keyring
import keyring.errors

from vaani.errors import KeyStoreError

SERVICE = "vaani"
ACCOUNT = "groq_api_key"


class ApiKeyStore:
    def __init__(self, backend=None) -> None:
        self._kr = backend or keyring

    def get(self) -> str:
        try:
            return self._kr.get_password(SERVICE, ACCOUNT) or ""
        except keyring.errors.KeyringError as exc:
            raise KeyStoreError(f"Keychain read failed: {type(exc).__name__}") from exc

    def set(self, key: str) -> None:
        key = key.strip()
        if not key:
            raise KeyStoreError("API key is empty")
        try:
            self._kr.set_password(SERVICE, ACCOUNT, key)
        except keyring.errors.KeyringError as exc:
            raise KeyStoreError(f"Keychain write failed: {type(exc).__name__}") from exc

    def delete(self) -> None:
        try:
            self._kr.delete_password(SERVICE, ACCOUNT)
        except keyring.errors.PasswordDeleteError:
            pass  # nothing stored
        except keyring.errors.KeyringError as exc:
            raise KeyStoreError(f"Keychain delete failed: {type(exc).__name__}") from exc
