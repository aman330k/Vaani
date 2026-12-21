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
