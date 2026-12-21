class VaaniError(Exception):
    """Base class for all expected app errors."""


class MissingKeyError(VaaniError):
    """No API key, or the provider rejected it."""


class RateLimitError(VaaniError):
    """Provider returned HTTP 429."""


class ProviderError(VaaniError):
    """Network failure or unexpected provider response."""


class NoSpeechError(VaaniError):
    """Transcription came back empty."""


class PasteBlockedError(VaaniError):
    """Could not send ⌘V (Accessibility missing). Text is left on the clipboard."""


class KeyStoreError(VaaniError):
    """Keychain read/write failed."""
