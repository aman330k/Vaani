import keyring.errors
import pytest

from vaani.apikey import ACCOUNT, SERVICE, ApiKeyStore
from vaani.errors import KeyStoreError


class FakeKeyring:
    def __init__(self):
        self.data = {}

    def get_password(self, service, account):
        return self.data.get((service, account))

    def set_password(self, service, account, password):
        self.data[(service, account)] = password

    def delete_password(self, service, account):
        if (service, account) not in self.data:
            raise keyring.errors.PasswordDeleteError("missing")
        del self.data[(service, account)]


class BrokenKeyring(FakeKeyring):
    def get_password(self, service, account):
        raise keyring.errors.KeyringError("locked: super-secret")


def test_roundtrip_uses_vaani_service_and_trims():
    backend = FakeKeyring()
    store = ApiKeyStore(backend)
    store.set("  k-test  ")
    assert backend.data == {(SERVICE, ACCOUNT): "k-test"}
    assert store.get() == "k-test"


def test_missing_key_is_empty_string():
    assert ApiKeyStore(FakeKeyring()).get() == ""


def test_empty_key_rejected():
    with pytest.raises(KeyStoreError):
        ApiKeyStore(FakeKeyring()).set("   ")


def test_delete_when_nothing_stored_is_fine():
    ApiKeyStore(FakeKeyring()).delete()


def test_backend_failure_wrapped_without_leaking_details():
    with pytest.raises(KeyStoreError) as info:
        ApiKeyStore(BrokenKeyring()).get()
    assert "super-secret" not in str(info.value)
