# Vaani — Implementation Plan

Each milestone runs end to end and is its own branch/commit set.

| # | Milestone | Done when | Status |
|---|---|---|---|
| M1 | CLI pipeline: wav file → transcribe → Lens cleanup → print | `python -m vaani sample.wav` works; unit tests green | done (17 tests, mocked HTTP; live Groq call not yet tried) |
| M2 | Mic recording + global hotkey (hold Right ⌥) | Hold key, speak, release → WAV in memory | code + unit tests done; manual mic/hotkey test pending |
| M3 | Paste at cursor + clipboard restore | Text lands in TextEdit/Slack/browser | code + unit tests done; manual test pending |
| M4 | Menu-bar app + floating pill + state machine | Icon/pill reflect states | code + unit tests done; manual test pending |
| M5 | Settings window, Keychain key, Lens picker/custom | Key never on disk; Lens switch works | code + unit tests done; manual test pending |
| M6 | History (SQLite) + re-run with other Lens | Off switch = nothing stored | code + unit tests done; manual test pending |
| M7 | Onboarding (permissions), error notifications, polish | Fresh-machine checklist passes | code + unit tests done; manual test pending |
| Later | Edit-selection mode, per-app Lens, snippets, `.app` packaging | — | backlog |

## Manual tests
See [MANUAL_TEST.md](MANUAL_TEST.md) (20 steps).

## Definition of done (every milestone)
Tests pass · no secrets/real audio in repo · docs/DECISIONS updated if a new choice was made · committed on a branch.
