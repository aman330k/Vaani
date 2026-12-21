# Vaani — Requirements (PRD) v0.1

Working name: **Vaani** (may change). Status: draft for review.

## 1. Problem
Typing is slower than speaking, and raw speech-to-text output is messy (filler words, no punctuation, wrong tone). Existing tools (Wispr Flow etc.) are paid or closed. Goal: a free, personal, macOS dictation app that turns speech into clean, styled text at the cursor in any app.

## 2. Goals (V1)
- Hold a hotkey, speak, release: clean text appears in the focused app within ~2 s for a typical 10 s utterance.
- Zero cost: Groq free-tier API for both transcription and cleanup.
- Output style selectable via **Lenses** (prompt presets).
- Private by default: API key in Keychain, history local-only and optional.
- Built from scratch in Python; no code copied from other projects.

## 3. Non-goals (V1)
Edit-selected-text mode, screen-aware context, per-app auto-Lens, voice snippets, streaming/live transcription, Windows/Linux, auto-update, code signing/notarization, App Store, telemetry of any kind.

## 4. User
Single user (the author), macOS 13+, Apple Silicon or Intel, English plus Hindi/Hinglish.

## 5. Functional requirements

| ID | Requirement | Acceptance |
|---|---|---|
| F1 | Menu-bar app with state icon (idle, listening, processing, error) | Icon changes within 200 ms of state change |
| F2 | Push-to-talk global hotkey, default `Right ⌥` hold; configurable | Recording starts on press, stops on release, works in any app |
| F3 | Mic capture 16 kHz mono; selectable input device | Recording under 0.3 s is discarded silently |
| F4 | Transcribe via Groq Whisper (`whisper-large-v3-turbo`), auto language | Returns text or a clear error |
| F5 | Cleanup via Groq LLM: remove fillers, fix punctuation/casing, resolve self-corrections, keep meaning | Cleanup never adds facts; falls back to raw transcript on LLM failure |
| F6 | Lenses: Plain, Email, Slack, Bullets, Commit message, Translate(X); user-defined Lenses | Active Lens changeable from menu; custom Lens = name + prompt |
| F7 | Paste result at cursor via ⌘V, then restore prior clipboard | Clipboard identical (text) after paste; failure leaves text on clipboard and notifies |
| F8 | Floating pill: waveform while recording, status while processing | Appears on press, disappears after paste/error |
| F9 | History: local SQLite, list, copy, re-run with another Lens, delete, clear all, on/off switch | Off = nothing persisted |
| F10 | Settings window: API key, hotkey, mic, default Lens, history toggle | Changes apply without restart |
| F11 | Onboarding: Microphone + Accessibility permission checklist, key entry, test dictation | Checklist shows live permission status |
| F12 | Errors surfaced as short notifications (no key, offline, rate-limited, no permission) | No silent failures |

## 6. Non-functional requirements
- **Latency:** p50 end-to-end under 2.5 s for 10 s audio on a normal connection.
- **Privacy:** audio is sent only to Groq and is never written to disk. Transcripts are stored only if history is on. No telemetry. Logs contain no user content or secrets.
- **Security:** key in macOS Keychain only; never in files, env, or repo. Transcripts/provider output treated as untrusted (never executed, never interpolated into shell).
- **Reliability:** retry once on transient network errors; 429 handled with a clear message.
- **Footprint:** idle CPU near 0%, memory under 200 MB.
- **Maintainability:** provider and formatter behind interfaces; unit tests use mocks, never live APIs; synthetic fixtures only.

## 7. Constraints and assumptions
- Groq free tier has rate and daily limits; the app must degrade gracefully.
- Requires macOS Microphone and Accessibility permissions (user-granted).
- Personal project: no employer data, code or accounts. Repo: `github.com/aman330k/Vaani`.

## 8. Success criteria
Dictate into Slack, Mail, browser and an IDE with correct pasted output on 20 consecutive tries; every F-row acceptance passes; unit tests green; documented manual test pass for mic, hotkey, Accessibility and paste.

## 9. Open questions
1. Final app name.
2. Default hotkey confirmation (`Right ⌥` hold).
3. Final Lens list.
4. Packaging: run from source (`make run`) vs `.app` via py2app in V1.1.
