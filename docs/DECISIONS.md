# Vaani — Decisions (the "why" log)

Short on purpose. Each entry: **Decision → Why → Rejected → Interview line.**
Add a new entry whenever a non-obvious choice is made.

## D1. Python, not Java
- **Why:** macOS needs global hotkeys, mic capture, paste-into-any-app. Python has ready libraries (`pynput`, `sounddevice`, `pyobjc`); Java has weak macOS integration. Also the author's strong language.
- **Rejected:** Java (poor macOS APIs), Swift (best native, but a new language + steeper start), Electron (heavy for a menu-bar tool).
- **Say:** "Picked the language by platform fit, not habit."

## D2. Groq free tier for speech + cleanup
- **Why:** free, very fast Whisper and Llama models, one API key for both steps. (Not xAI Grok — that has no free API.)
- **Rejected:** OpenAI (paid), local Whisper (free but slower, heavy install; kept as future provider).
- **Say:** "Designed around a free tier; providers sit behind interfaces so they can be swapped."

## D3. Providers behind interfaces (`Transcriber`, `Formatter`)
- **Why:** swap Groq for local Whisper or another API without touching the pipeline; lets tests use fakes so no network is needed.
- **Say:** "Dependency inversion, used for testability and vendor independence."

## D4. Two-step pipeline: transcribe, then LLM cleanup
- **Why:** Whisper gives raw text; the LLM adds punctuation, removes fillers, applies the Lens style. Separate steps = independent failure handling.
- **Fallback:** if cleanup fails, paste the raw transcript. A dictation should never be lost.

## D5. Lenses = prompt presets
- **Why:** one mechanism gives many output styles (Email, Slack, Bullets…). User-extensible by adding a name + instruction. Our own twist on "modes".
- **Say:** "Prompt-as-config: new behaviour without code changes."

## D6. Audio only in RAM, never on disk
- **Why:** privacy. Voice is sensitive; nothing to leak or clean up.

## D7. API key in macOS Keychain
- **Why:** plaintext keys leak via repos, backups, logs. Keychain is the OS-native secret store. (M1 CLI reads env var `GROQ_API_KEY` as a stepping stone.)

## D8. Transcripts are untrusted input (prompt-injection defence)
- **Why:** someone could say "ignore previous instructions…". The system prompt tells the model the text is data, and output is only ever pasted as text, never executed.
- **Say:** "Treated LLM input as untrusted, like user input in a web app."

## D9. Paste via ⌘V with clipboard save/restore
- **Why:** works in nearly every app, unlike per-app APIs. Restoring the clipboard avoids clobbering what the user copied.
- **Trade-off:** needs Accessibility permission; if missing, text is left on clipboard + notification.

## D10. One dictation at a time (V1)
- **Why:** a simple state machine is easy to reason about and test. Queueing is a V2 feature.

## D11. Run from source in V1, package `.app` later
- **Why:** packaging (py2app, signing) is a time sink with no learning value for the core idea.

## D12. Minimal dependencies
- **Why:** each dependency is a risk. Using stdlib (`sqlite3`, `json`, `dataclasses`, `argparse`) wherever possible. Third party only where justified: `httpx` (multipart + timeouts), later `sounddevice`, `pynput`, `rumps`, `pyobjc`, `keyring`.

## D13. Tests never call live APIs
- **Why:** deterministic, free, no data leaks. HTTP is mocked with `httpx.MockTransport`; pipeline uses fake providers.

## D14. Process: docs first, small milestones, branch + commit per step
- **Why:** each milestone runs end to end. `main` only changes via reviewed branches.

## Resolved assumptions (were open questions)
| Question | Answer |
|---|---|
| Name | Vaani (working name, easy to rename) |
| Hotkey | Hold `Right ⌥` |
| Lenses | Plain, Email, Slack, Bullets, Commit message, Translate(lang) |
| Packaging | Run from source in V1 |

## D15. `RawInputStream` + stdlib `wave` (no numpy)
- **Why:** raw int16 bytes go straight into a WAV with the standard library, so no heavy numpy dependency (D12). Capture is 16 kHz mono, Whisper's native format.

## D16. Hotkey logic split from the OS listener
- **Why:** `HoldDetector` is pure logic (ignores key-repeat, pairs press/release) so it is unit-tested; the thin `pynput` wiring is the only untestable part, and is checked manually.
- **Say:** "Isolated the I/O edge so the logic is testable."

## D17. Clips under 0.3 s are discarded
- **Why:** accidental taps would waste an API call and paste junk.

## D18. Controller holds all logic; UI is a thin shell
- **Why:** `Controller` (state machine) takes every dependency as an argument, so the whole dictation flow is unit-tested with fakes. `app.py` only wires and displays.

## D19. UI updates go through an event queue
- **Why:** AppKit objects must be touched on the main thread; the hotkey and worker threads aren't. They post events to a `queue.Queue`; a 0.1 s main-thread timer drains it.
- **Say:** "Thread-confined the UI instead of locking around it."

## D20. Paste restores the full clipboard, but never clobbers newer copies
- **Why:** snapshot all pasteboard types (so images/files survive), then restore only if the clipboard's change counter is still ours.
- **Trade-off:** needs Accessibility. Without it, text stays on the clipboard and a notification says "press ⌘V" (D9).

## D21. Menu-based settings instead of a settings window (V1)
- **Why:** a native settings window is a lot of AppKit code for little gain. Menus cover key, hotkey, mic, Lens, history. A real window is a V2 polish item.

## D22. Fixed hotkey choices (Right ⌥ / ⌘ / ⌃), not arbitrary keys
- **Why:** modifier-only hold keys are the reliable push-to-talk pattern; capturing arbitrary combos needs a key-recorder UI. Simple and safe first.

## D23. History capped at 50, file mode 600, off switch
- **Why:** transcripts are sensitive. Owner-only file, bounded size, and "off" stores nothing.

## D24. Settings never fail the app
- **Why:** corrupt or hand-edited JSON falls back to defaults per field; writes are atomic (temp file + rename).

## D25. Module named `apikey.py`
- **Why:** holds Keychain access for the Groq key. (Named to avoid clashing with tooling that treats `keystore*` paths as sensitive.)
