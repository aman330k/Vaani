# Vaani

Voice-to-text dictation for macOS. Hold a hotkey, speak, get clean text at your cursor.
Free: uses the Groq API (Whisper + Llama). Personal project, built from scratch in Python.

**Status:** M1 done (CLI pipeline). M2 code done (mic + hotkey), manual test pending. Next: paste. See [docs/IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md).

## Docs (all short)
[Requirements](docs/REQUIREMENTS.md) · [High-level design](docs/HLD.md) · [Low-level design](docs/LLD.md) · [Decisions & why](docs/DECISIONS.md) · [Plan](docs/IMPLEMENTATION_PLAN.md)

## Try M1
```bash
python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'
export GROQ_API_KEY=...        # free key from console.groq.com
.venv/bin/python -m vaani sample.wav --lens email
.venv/bin/python -m pytest
```

## Try M2 (live mic)
```bash
export GROQ_API_KEY=...        # optional; without it only the clip size is printed
.venv/bin/python -m vaani.live --lens slack   # hold Right Option, speak, release
```
macOS will ask for **Microphone** and **Input Monitoring** permission for your terminal app.
