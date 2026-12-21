"""Menu-bar app. Wires everything together; contains no business logic.

Threading rule: the hotkey listener and worker threads never touch UI objects.
They post events to a queue; a main-thread timer drains it and updates the UI.
"""

import queue
import threading
import time
from collections import deque

import rumps

from vaani import hotkey
from vaani.apikey import ApiKeyStore
from vaani.audio import Recorder, list_input_devices
from vaani.controller import Controller, State
from vaani.errors import MissingKeyError, VaaniError
from vaani.history import HistoryStore
from vaani.lenses import BUILTIN_LENSES
from vaani.macos import (
    MacClipboard,
    MacKeySender,
    accessibility_trusted,
    input_monitoring_granted,
    open_privacy_pane,
)
from vaani.paste import PasteService
from vaani.pill import Pill, render_bars
from vaani.pipeline import Pipeline
from vaani.providers.groq import GroqFormatter, GroqTranscriber
from vaani.settings import SettingsStore

ICONS = {State.IDLE: "🎙", State.RECORDING: "🔴", State.PROCESSING: "⏳", State.ERROR: "⚠️"}
HOTKEY_LABELS = {"right_option": "Right ⌥ (Option)", "right_command": "Right ⌘ (Command)", "right_control": "Right ⌃ (Control)"}
ERROR_ICON_SECONDS = 3.0
TICK_SECONDS = 0.1


def _reset(item: rumps.MenuItem) -> None:
    """Empty a submenu. rumps' clear() fails on an item that has no submenu yet."""
    if getattr(item, "_menu", None) is not None:
        item.clear()


class VaaniApp(rumps.App):
    def __init__(self) -> None:
        super().__init__("Vaani", title=ICONS[State.IDLE], quit_button="Quit Vaani")
        self._settings_store = SettingsStore()
        self.settings = self._settings_store.load()
        self._keys = ApiKeyStore()
        self._history = HistoryStore(enabled=self.settings.history_enabled)
        self._recorder = Recorder(device=self.settings.input_device)
        self._clipboard = MacClipboard()
        self._events: queue.Queue = queue.Queue()
        self._levels: deque[float] = deque(maxlen=12)
        self._state = State.IDLE
        self._error_until = 0.0
        self._pill: Pill | None = None
        self._listener = None

        paste = PasteService(self._clipboard, MacKeySender(), accessibility_trusted)
        self._controller = Controller(
            recorder=self._recorder,
            pipeline_factory=self._make_pipeline,
            paste=paste,
            history=self._history,
            get_settings=lambda: self.settings,
            notify=lambda message, is_error: self._events.put(("notify", message, is_error)),
            on_state=lambda state: self._events.put(("state", state)),
        )
        self._build_menu()
        self._start_listener()
        rumps.Timer(self._tick, TICK_SECONDS).start()
        self._first_run_timer = rumps.Timer(self._first_run, 1)
        self._first_run_timer.start()

    # ---------- wiring ----------

    def _make_pipeline(self) -> Pipeline:
        key = self._keys.get()
        if not key:
            raise MissingKeyError("No Groq API key yet. Vaani menu > Settings > Set API key.")
        return Pipeline(GroqTranscriber(key), GroqFormatter(key))

    def _start_listener(self) -> None:
        if self._listener is not None:
            self._listener.stop()
        self._listener = hotkey.listen(
            self._controller.on_hold_start, self._controller.on_hold_end, self.settings.hotkey
        )

    def _save(self) -> None:
        self._settings_store.save(self.settings)

    def _say(self, message: str, is_error: bool = False) -> None:
        self._events.put(("notify", message, is_error))

    # ---------- menu ----------

    def _build_menu(self) -> None:
        self._status = rumps.MenuItem("Ready", callback=None)
        self._lens_menu = rumps.MenuItem("Lens (output style)")
        self._recent_menu = rumps.MenuItem("Recent")
        self._rerun_menu = rumps.MenuItem("Re-run last as…")
        self._hotkey_menu = rumps.MenuItem("Hotkey")
        self._mic_menu = rumps.MenuItem("Microphone")
        self._history_toggle = rumps.MenuItem("Save history", callback=self._toggle_history)
        settings_menu = rumps.MenuItem("Settings")
        settings_menu.update([
            rumps.MenuItem("Set Groq API key…", callback=self._set_key),
            self._hotkey_menu,
            self._mic_menu,
            self._history_toggle,
        ])
        self.menu = [
            self._status,
            None,
            self._lens_menu,
            self._recent_menu,
            self._rerun_menu,
            rumps.MenuItem("Clear history", callback=self._clear_history),
            None,
            settings_menu,
            rumps.MenuItem("Setup check…", callback=lambda _: self._show_setup()),
        ]
        self._refresh_lens_menu()
        self._refresh_history_menus()
        self._refresh_hotkey_menu()
        self._refresh_mic_menu()
        self._history_toggle.state = int(self.settings.history_enabled)

    def _refresh_lens_menu(self) -> None:
        _reset(self._lens_menu)
        current = self.settings.default_lens.lower()
        names = [*BUILTIN_LENSES, *self.settings.custom_lenses]
        if current.startswith("translate:"):
            names.append(current)
        for name in names:
            item = rumps.MenuItem(name, callback=self._pick_lens)
            item.state = int(name.lower() == current)
            self._lens_menu.add(item)
        self._lens_menu.add(None)
        self._lens_menu.add(rumps.MenuItem("Translate to…", callback=self._pick_translate))
        self._lens_menu.add(rumps.MenuItem("Add custom lens…", callback=self._add_lens))

    def _refresh_history_menus(self) -> None:
        _reset(self._recent_menu)
        _reset(self._rerun_menu)
        entries = self._history.recent(5)
        if not entries:
            self._recent_menu.add(rumps.MenuItem("(empty)", callback=None))
        for entry in entries:
            label = entry.final.replace("\n", " ")
            item = rumps.MenuItem(label[:60] + ("…" if len(label) > 60 else ""), callback=self._copy_entry)
            item.entry_id = entry.id
            self._recent_menu.add(item)
        if entries:
            for name in [*BUILTIN_LENSES, *self.settings.custom_lenses]:
                self._rerun_menu.add(rumps.MenuItem(name, callback=self._rerun_last))
        else:
            self._rerun_menu.add(rumps.MenuItem("(no history)", callback=None))

    def _refresh_hotkey_menu(self) -> None:
        _reset(self._hotkey_menu)
        for key_name, label in HOTKEY_LABELS.items():
            item = rumps.MenuItem(label, callback=self._pick_hotkey)
            item.key_name = key_name
            item.state = int(key_name == self.settings.hotkey)
            self._hotkey_menu.add(item)

    def _refresh_mic_menu(self) -> None:
        _reset(self._mic_menu)
        default = rumps.MenuItem("System default", callback=self._pick_mic)
        default.device = None
        default.state = int(self.settings.input_device is None)
        self._mic_menu.add(default)
        try:
            devices = list_input_devices()
        except Exception:  # PortAudio can fail to enumerate; menu still works with the default
            devices = []
        for name in devices:
            item = rumps.MenuItem(name, callback=self._pick_mic)
            item.device = name
            item.state = int(name == self.settings.input_device)
            self._mic_menu.add(item)

    # ---------- menu actions ----------

    def _pick_lens(self, sender) -> None:
        self.settings.default_lens = sender.title
        self._save()
        self._refresh_lens_menu()

    def _pick_translate(self, _) -> None:
        response = rumps.Window("Translate dictation into which language?", "Translate", "english",
                                ok="Use", cancel="Cancel", dimensions=(240, 24)).run()
        language = response.text.strip().lower()
        if response.clicked and language and ":" not in language:
            self.settings.default_lens = f"translate:{language}"
            self._save()
            self._refresh_lens_menu()

    def _add_lens(self, _) -> None:
        name_resp = rumps.Window("Name for the new lens (one word):", "Add lens", ok="Next", cancel="Cancel",
                                 dimensions=(240, 24)).run()
        name = name_resp.text.strip().lower()
        if not name_resp.clicked or not name or ":" in name or name in BUILTIN_LENSES:
            return
        text_resp = rumps.Window("How should the text be formatted? (an instruction, e.g. 'Write as a formal letter')",
                                 "Add lens", ok="Save", cancel="Cancel", dimensions=(320, 80)).run()
        if text_resp.clicked and text_resp.text.strip():
            self.settings.custom_lenses[name] = text_resp.text.strip()
            self.settings.default_lens = name
            self._save()
            self._refresh_lens_menu()
            self._refresh_history_menus()

    def _set_key(self, _) -> None:
        response = rumps.Window("Paste your Groq API key. It is stored in the macOS Keychain.", "Groq API key",
                                ok="Save", cancel="Cancel", dimensions=(320, 24), secure=True).run()
        if not response.clicked or not response.text.strip():
            return
        try:
            self._keys.set(response.text)
            self._say("API key saved to Keychain.")
        except VaaniError as exc:
            self._say(str(exc), True)

    def _pick_hotkey(self, sender) -> None:
        self.settings.hotkey = sender.key_name
        self._save()
        self._start_listener()
        self._refresh_hotkey_menu()

    def _pick_mic(self, sender) -> None:
        self.settings.input_device = sender.device
        self._recorder.device = sender.device
        self._save()
        self._refresh_mic_menu()

    def _toggle_history(self, sender) -> None:
        self.settings.history_enabled = not self.settings.history_enabled
        self._history.enabled = self.settings.history_enabled
        sender.state = int(self.settings.history_enabled)
        self._save()

    def _clear_history(self, _) -> None:
        self._history.clear()
        self._refresh_history_menus()

    def _copy_entry(self, sender) -> None:
        entry = self._history.get(sender.entry_id)
        if entry:
            self._clipboard.set_text(entry.final)
            self._say("Copied to clipboard.")

    def _rerun_last(self, sender) -> None:
        entries = self._history.recent(1)
        if not entries:
            return
        entry, lens_name = entries[0], sender.title

        def work() -> None:
            try:
                text = self._controller.rerun(entry, lens_name)
                self._events.put(("copy", text))
            except (VaaniError, ValueError) as exc:
                self._say(str(exc), True)

        threading.Thread(target=work, daemon=True).start()
        self._say(f"Re-running as {lens_name}…")

    # ---------- onboarding ----------

    def _first_run(self, timer) -> None:
        timer.stop()
        if not self._keys.get():
            rumps.alert("Welcome to Vaani",
                        "1. Paste your free Groq API key next.\n"
                        "2. Allow Microphone when macOS asks on your first dictation.\n"
                        "3. Grant Accessibility (paste) and Input Monitoring (hotkey) to the app that "
                        "launched Vaani, e.g. Terminal, then restart it.\n\n"
                        "Hold the hotkey, speak, release.")
            self._set_key(None)
        self._show_setup()

    def _show_setup(self) -> None:
        checks = [
            ("Groq API key saved", bool(self._keys.get())),
            ("Accessibility (needed to paste)", accessibility_trusted()),
            ("Input Monitoring (needed for hotkey)", input_monitoring_granted()),
        ]
        lines = [f"{'✅' if ok else '❌'}  {label}" for label, ok in checks]
        lines.append("\nMicrophone: macOS asks the first time you dictate.")
        missing_access = not checks[1][1]
        missing_input = not checks[2][1]
        if not (missing_access or missing_input):
            rumps.alert("Setup check", "\n".join(lines))
            return
        clicked = rumps.alert("Setup check", "\n".join(lines), ok="Close", cancel="Open privacy settings")
        if not clicked:  # 0 = the cancel button
            open_privacy_pane("accessibility" if missing_access else "input_monitoring")

    # ---------- main-thread event pump ----------

    def _tick(self, _) -> None:
        while True:
            try:
                event = self._events.get_nowait()
            except queue.Empty:
                break
            self._handle_event(event)
        if self._state is State.RECORDING:
            self._levels.append(self._recorder.level)
            self._show_pill(f"●  {render_bars(self._levels)}")

    def _handle_event(self, event: tuple) -> None:
        kind = event[0]
        if kind == "state":
            self._state = event[1]
            if self._state is State.ERROR:
                self._error_until = time.time() + ERROR_ICON_SECONDS
            elif self._state is State.RECORDING:
                self._levels.clear()
            elif self._state is State.PROCESSING:
                self._show_pill("Transcribing…")
            elif self._state is State.IDLE:
                self._hide_pill()
                self._refresh_history_menus()
            self.title = ICONS[State.ERROR] if time.time() < self._error_until else ICONS[self._state]
        elif kind == "notify":
            _, message, is_error = event
            self._status.title = f"{'⚠️ ' if is_error else ''}{message}"[:80]
            try:
                rumps.notification("Vaani", "", message)
            except Exception:  # notifications need an app bundle; the status line still shows it
                pass
        elif kind == "copy":
            self._clipboard.set_text(event[1])
            self._status.title = "Re-run result copied to clipboard."
            self._refresh_history_menus()

    def _show_pill(self, text: str) -> None:
        if self._pill is None:
            self._pill = Pill()
        self._pill.show(text)

    def _hide_pill(self) -> None:
        if self._pill is not None:
            self._pill.hide()


def main() -> int:
    VaaniApp().run()
    return 0
