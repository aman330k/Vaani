# Manual test checklist (run on your Mac before relying on Vaani)

Setup: `make setup`, then `make run`. The menu-bar shows 🎙. Permissions go to the app that launched Vaani (Terminal/iTerm).

| # | Step | Expect | ✓ |
|---|---|---|---|
| 1 | First launch | Welcome alert, then API key prompt, then Setup check | |
| 2 | Paste Groq key | "API key saved to Keychain." Key is not in `~/Library/Application Support/Vaani/` | |
| 3 | Setup check | ✅ for key; ❌ items open the right Privacy pane. Grant Accessibility + Input Monitoring, restart | |
| 4 | Hold Right ⌥, speak 3 s, release (cursor in TextEdit) | 🔴 + pill with bars → ⏳ "Transcribing…" → clean text pasted | |
| 5 | macOS Microphone prompt (first time only) | Allow, then retry step 4 | |
| 6 | Copy "keep-me" first, dictate, then ⌘V | Pastes "keep-me" (clipboard restored) | |
| 7 | Quick tap (<0.3 s) | Nothing happens | |
| 8 | Switch Lens to Slack / Bullets / Email, dictate "um so basically meeting at five no six" | Style changes; "six" wins | |
| 9 | Lens > Translate to… `hindi` | Output in Hindi | |
| 10 | Lens > Add custom lens… | New lens appears and works | |
| 11 | Dictate in Slack, Mail, browser, IDE | Pastes correctly in each | |
| 12 | Recent > click an item | Copied to clipboard | |
| 13 | Re-run last as… > email | Result copied | |
| 14 | Settings > Save history off, dictate, check Recent | New dictation not stored | |
| 15 | Clear history | Recent shows (empty) | |
| 16 | Settings > Hotkey > Right ⌘ | New key works, old doesn't | |
| 17 | Settings > Microphone > pick one | Records from it | |
| 18 | Wi-Fi off, dictate | Error shown, app returns to 🎙 | |
| 19 | Remove Accessibility, dictate | Text copied + "press ⌘V" notice | |
| 20 | Wrong API key | "Groq rejected the API key" | |

Report failures with the step number and the status line text.
