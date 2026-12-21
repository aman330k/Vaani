"""Constants. Model names are Groq's; verify against Groq docs if a call 404s."""

GROQ_BASE_URL = "https://api.groq.com/openai/v1"
TRANSCRIBE_MODEL = "whisper-large-v3-turbo"
FORMAT_MODEL = "llama-3.3-70b-versatile"
HTTP_TIMEOUT_SECONDS = 30.0
FORMAT_TEMPERATURE = 0.2
SAMPLE_RATE = 16000  # Whisper's native rate; mono int16
MIN_RECORDING_SECONDS = 0.3  # shorter clips are treated as accidental taps

# Local storage (no secrets here; the API key lives in the Keychain)
from pathlib import Path  # noqa: E402

APP_SUPPORT_DIR = Path.home() / "Library" / "Application Support" / "Vaani"
SETTINGS_PATH = APP_SUPPORT_DIR / "settings.json"
HISTORY_PATH = APP_SUPPORT_DIR / "history.sqlite"
PASTE_RESTORE_DELAY_SECONDS = 0.25  # let the target app read the clipboard before we restore it
HISTORY_LIMIT = 50  # entries kept; older ones are pruned
