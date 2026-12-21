# Vaani — Low-Level Design (short)

## Package layout
```
vaani/
  errors.py          error types
  config.py          constants (URLs, model names, timeouts)
  lenses.py          Lens + built-ins + lookup
  providers/
    base.py          Transcriber / Formatter interfaces (Protocol)
    groq.py          Groq implementations (httpx)
  pipeline.py        wav bytes -> Result(raw, final, warning)
  cli.py             `python -m vaani file.wav --lens email`
  audio.py           Recorder: mic -> WAV bytes in RAM (M2)
  hotkey.py          HoldDetector (pure) + pynput listener (M2)
  live.py            demo: hold Right Option, speak, release (M2)
  paste.py           PasteService: save clipboard, set, send ⌘V, restore (M3)
  macos.py           PyObjC adapters: pasteboard, key events, permission checks (M3/M7)
  controller.py      State machine: IDLE/RECORDING/PROCESSING (M4)
  app.py, pill.py    Menu-bar app + floating pill, event-queue pump (M4)
  apikey.py          Groq key in macOS Keychain (M5)
  settings.py        JSON settings, validated, atomic save (M5)
  history.py         SQLite history, capped, mode 600 (M6)
tests/               pytest, fakes + mocked HTTP
```

## Key types
```python
@dataclass(frozen=True)
class Lens:  name: str; instruction: str

class Transcriber(Protocol):  def transcribe(self, wav: bytes) -> str
class Formatter(Protocol):    def format(self, text: str, lens: Lens) -> str

@dataclass(frozen=True)
class Result: raw: str; final: str; warning: str | None
```

## Pipeline rules
1. `raw = transcriber.transcribe(wav)`; empty → `NoSpeechError`.
2. `final = formatter.format(raw, lens)`.
3. Formatter error → `final = raw`, `warning` set. Transcriber error → raised.

## Errors
`VaaniError` → `MissingKeyError` (no/invalid key), `RateLimitError` (429), `ProviderError` (other HTTP/network), `NoSpeechError`.

## Groq provider
- Retry **once** on network error or 5xx. No retry on 4xx.
- 401/403 → `MissingKeyError`; 429 → `RateLimitError`.
- Key is passed in, never logged, never in error messages.
- Transcribe: multipart POST (file, model) → `{"text": ...}`.
- Format: chat completion, `temperature=0.2`, system = safety preamble + Lens instruction, user = raw text.

## Lens lookup
`get_lens("email")` case-insensitive. `get_lens("translate:hindi")` builds a translate Lens on the fly. Unknown → `ValueError` listing valid names.

## Python concepts used (for learning)
| Concept | Where | One-liner |
|---|---|---|
| `@dataclass(frozen=True)` | Lens, Result | Immutable value objects with no boilerplate |
| `typing.Protocol` | providers/base.py | Interface by shape ("duck typing" with type checks) |
| Dependency injection | Pipeline.__init__ | Pass dependencies in; swap fakes in tests |
| `httpx.MockTransport` | tests | Fake HTTP server in-process |
| `pytest` fixtures/asserts | tests | Plain functions + `assert` |
| venv + `pyproject.toml` | root | Isolated deps; one file for metadata |

## Flow in the app
hotkey thread → `Controller.on_hold_*` → worker thread runs pipeline → paste → state events → queue → main-thread timer updates menu icon and pill.

## Test plan
- Unit: lens lookup, pipeline happy path, formatter-fallback, empty speech, Groq provider status→error mapping, retry behaviour, request shape (headers/body) via MockTransport.
- Manual (documented before merge): mic, hotkey, Accessibility, paste, Keychain.
