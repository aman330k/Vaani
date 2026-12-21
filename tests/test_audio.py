import io
import wave

from vaani.audio import Recorder, encode_wav

RATE = 16000


class FakeStream:
    def __init__(self):
        self.started = self.stopped = self.closed = False

    def start(self):
        self.started = True

    def stop(self):
        self.stopped = True

    def close(self):
        self.closed = True


def make_recorder():
    holder = {}

    def factory(callback):
        holder["callback"] = callback
        holder["stream"] = FakeStream()
        return holder["stream"]

    return Recorder(stream_factory=factory, sample_rate=RATE, min_seconds=0.3), holder


def feed(holder, seconds):
    holder["callback"](b"\x00\x01" * int(RATE * seconds), None, None, None)


def test_returns_valid_wav_with_recorded_audio():
    recorder, holder = make_recorder()
    recorder.start()
    feed(holder, 0.5)
    wav = recorder.stop()
    with wave.open(io.BytesIO(wav)) as f:
        assert (f.getnchannels(), f.getsampwidth(), f.getframerate()) == (1, 2, RATE)
        assert f.getnframes() == int(RATE * 0.5)
    assert holder["stream"].stopped and holder["stream"].closed


def test_too_short_clip_discarded():
    recorder, holder = make_recorder()
    recorder.start()
    feed(holder, 0.1)
    assert recorder.stop() is None


def test_stop_without_start_returns_none():
    recorder, _ = make_recorder()
    assert recorder.stop() is None


def test_second_recording_does_not_include_first():
    recorder, holder = make_recorder()
    recorder.start()
    feed(holder, 0.5)
    recorder.stop()
    recorder.start()
    feed(holder, 0.4)
    with wave.open(io.BytesIO(recorder.stop())) as f:
        assert f.getnframes() == int(RATE * 0.4)


def test_encode_wav_roundtrip_length():
    pcm = b"\x00\x00" * 100
    with wave.open(io.BytesIO(encode_wav(pcm, RATE))) as f:
        assert f.getnframes() == 100


def test_level_tracks_loudness_and_resets_on_stop():
    from array import array

    recorder, holder = make_recorder()
    recorder.start()
    loud = array("h", [20000, -20000] * 800).tobytes()
    holder["callback"](loud, None, None, None)
    assert recorder.level > 0.9
    recorder.stop()
    assert recorder.level == 0.0


def test_silence_has_zero_level():
    recorder, holder = make_recorder()
    recorder.start()
    holder["callback"](b"\x00\x00" * 800, None, None, None)
    assert recorder.level == 0.0
