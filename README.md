# Vaani

Voice-to-text dictation for macOS. Hold a hotkey, speak, get clean text at your cursor.
Free: uses the Groq API (Whisper + Llama). Personal project, built from scratch in Python.

**Status:** V1 feature-complete in code (M1–M7), 66 unit tests passing. Needs your manual test on a Mac: [docs/MANUAL_TEST.md](docs/MANUAL_TEST.md).

## Run it
```bash
make setup   # venv + dependencies
make run     # menu-bar app (🎙). Set your free Groq key from the menu
make test
```
Hold **Right ⌥**, speak, release: clean text is pasted at your cursor.
macOS permissions (Microphone, Accessibility, Input Monitoring) are requested for the app that launched it, e.g. Terminal.

## Docs (all short)
[Requirements](docs/REQUIREMENTS.md) · [High-level design](docs/HLD.md) · [Low-level design](docs/LLD.md) · [Decisions & why](docs/DECISIONS.md) · [Plan](docs/IMPLEMENTATION_PLAN.md) · [Manual tests](docs/MANUAL_TEST.md)

## Dev tools
```bash
.venv/bin/python -m vaani sample.wav --lens email   # file mode (needs GROQ_API_KEY env var)
.venv/bin/python -m vaani.live                       # terminal hotkey demo
```
