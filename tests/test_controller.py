from vaani.controller import Controller, State
from vaani.errors import MissingKeyError, PasteBlockedError, ProviderError
from vaani.history import HistoryStore
from vaani.pipeline import Pipeline, Result
from vaani.settings import Settings


class FakeRecorder:
    def __init__(self, wav=b"wav", start_error=None):
        self.wav, self.start_error, self.started = wav, start_error, False

    def start(self):
        if self.start_error:
            raise self.start_error
        self.started = True

    def stop(self):
        self.started = False
        return self.wav


class FakePaste:
    def __init__(self, error=None):
        self.error, self.pasted = error, []

    def paste(self, text):
        if self.error:
            raise self.error
        self.pasted.append(text)


class FakePipeline:
    def __init__(self, result=None, error=None):
        self.result, self.error, self.lenses = result, error, []

    def run(self, wav, lens):
        self.lenses.append(lens.name)
        if self.error:
            raise self.error
        return self.result

    def reformat(self, raw, lens):
        return Result(raw=raw, final=f"{lens.name}:{raw}")


def build(recorder=None, pipeline=None, paste=None, settings=None, factory_error=None):
    recorder = recorder or FakeRecorder()
    pipeline = pipeline or FakePipeline(Result("raw text", "Clean text."))
    paste = paste or FakePaste()
    history = HistoryStore(":memory:")
    notes, states = [], []

    def factory():
        if factory_error:
            raise factory_error
        return pipeline

    controller = Controller(
        recorder, factory, paste, history, lambda: settings or Settings(),
        notify=lambda msg, err: notes.append((msg, err)),
        on_state=states.append,
        run_async=lambda fn: fn(),  # run synchronously for deterministic tests
    )
    return controller, recorder, pipeline, paste, history, notes, states


def dictate(controller):
    controller.on_hold_start()
    controller.on_hold_end()


def test_happy_path_pastes_saves_history_and_returns_to_idle():
    controller, _, pipeline, paste, history, notes, states = build()
    dictate(controller)
    assert paste.pasted == ["Clean text."]
    assert [e.final for e in history.recent()] == ["Clean text."]
    assert states == [State.RECORDING, State.PROCESSING, State.IDLE]
    assert controller.state is State.IDLE and notes == []
    assert pipeline.lenses == ["plain"]


def test_uses_configured_custom_lens():
    settings = Settings(default_lens="formal", custom_lenses={"formal": "Write formally."})
    controller, _, pipeline, *_ = build(settings=settings)
    dictate(controller)
    assert pipeline.lenses == ["formal"]


def test_too_short_recording_does_nothing():
    controller, _, pipeline, paste, history, notes, states = build(recorder=FakeRecorder(wav=None))
    dictate(controller)
    assert paste.pasted == [] and pipeline.lenses == [] and notes == []
    assert states == [State.RECORDING, State.IDLE]


def test_press_while_busy_is_ignored():
    controller, recorder, *_ = build()
    controller.on_hold_start()
    recorder.started = False
    controller.on_hold_start()  # second press while RECORDING
    assert recorder.started is False


def test_release_without_press_ignored():
    controller, _, pipeline, paste, *_ = build()
    controller.on_hold_end()
    assert pipeline.lenses == [] and paste.pasted == []


def test_missing_key_notifies_error_and_recovers():
    controller, _, _, paste, history, notes, states = build(factory_error=MissingKeyError("no key"))
    dictate(controller)
    assert notes == [("no key", True)]
    assert State.ERROR in states and controller.state is State.IDLE
    assert paste.pasted == [] and history.recent() == []


def test_provider_error_from_pipeline_recovers():
    controller, *_, notes, states = build(pipeline=FakePipeline(error=ProviderError("down")))
    dictate(controller)
    assert notes == [("down", True)] and controller.state is State.IDLE


def test_paste_blocked_is_a_notice_not_an_error_and_history_kept():
    controller, _, _, _, history, notes, states = build(paste=FakePaste(PasteBlockedError("copied")))
    dictate(controller)
    assert notes == [("copied", False)]
    assert State.ERROR not in states
    assert len(history.recent()) == 1


def test_cleanup_warning_is_surfaced_and_raw_pasted():
    pipeline = FakePipeline(Result("raw", "raw", warning="Cleanup skipped: x"))
    controller, _, _, paste, _, notes, _ = build(pipeline=pipeline)
    dictate(controller)
    assert paste.pasted == ["raw"] and notes == [("Cleanup skipped: x", False)]


def test_unexpected_exception_never_leaves_app_stuck():
    controller, *_, notes, states = build(pipeline=FakePipeline(error=RuntimeError("boom secret text")))
    dictate(controller)
    assert controller.state is State.IDLE
    assert "secret" not in notes[0][0]  # message names the type only, never content


def test_mic_failure_returns_to_idle_with_error():
    controller, *_, notes, states = build(recorder=FakeRecorder(start_error=OSError("no device")))
    controller.on_hold_start()
    assert controller.state is State.IDLE and notes[0][1] is True
    assert states == [State.ERROR, State.IDLE]


def test_history_off_setting_respected():
    controller, _, _, _, history, *_ = build(settings=Settings(history_enabled=False))
    dictate(controller)
    assert history.recent() == []


def test_rerun_reformats_saved_raw_with_other_lens():
    controller, _, _, _, history, *_ = build()
    dictate(controller)
    entry = history.recent()[0]
    assert controller.rerun(entry, "email") == "email:raw text"
