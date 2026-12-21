"""Constants. Model names are Groq's; verify against Groq docs if a call 404s."""

GROQ_BASE_URL = "https://api.groq.com/openai/v1"
TRANSCRIBE_MODEL = "whisper-large-v3-turbo"
FORMAT_MODEL = "llama-3.3-70b-versatile"
HTTP_TIMEOUT_SECONDS = 30.0
FORMAT_TEMPERATURE = 0.2
SAMPLE_RATE = 16000  # Whisper's native rate; mono int16
MIN_RECORDING_SECONDS = 0.3  # shorter clips are treated as accidental taps
