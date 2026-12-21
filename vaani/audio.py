"""Mic capture into RAM. Audio is never written to disk."""

import io
import threading
import wave
from collections.abc import Callable

from vaani import config

BYTES_PER_SAMPLE = 2  # int16 mono


def encode_wav(pcm: bytes, sample_rate: int) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(BYTES_PER_SAMPLE)
        wav.setframerate(sample_rate)
        wav.writeframes(pcm)
    return buffer.getvalue()


def _default_stream_factory(sample_rate: int) -> Callable:
    def make(callback):
        import sounddevice  # imported lazily so tests don't need PortAudio

        return sounddevice.RawInputStream(
            samplerate=sample_rate, channels=1, dtype="int16", callback=callback
        )

    return make


class Recorder:
    """start() opens the mic; stop() returns WAV bytes, or None if too short."""

    def __init__(
        self,
        stream_factory: Callable | None = None,
        sample_rate: int = config.SAMPLE_RATE,
        min_seconds: float = config.MIN_RECORDING_SECONDS,
    ) -> None:
        self._factory = stream_factory or _default_stream_factory(sample_rate)
        self._sample_rate = sample_rate
        self._min_seconds = min_seconds
        self._chunks: list[bytes] = []
        self._lock = threading.Lock()
        self._stream = None

    def start(self) -> None:
        if self._stream is not None:
            return
        self._chunks = []
        self._stream = self._factory(self._on_audio)
        self._stream.start()

    def stop(self) -> bytes | None:
        stream, self._stream = self._stream, None
        if stream is None:
            return None
        stream.stop()
        stream.close()
        with self._lock:
            pcm = b"".join(self._chunks)
            self._chunks = []
        seconds = len(pcm) / (BYTES_PER_SAMPLE * self._sample_rate)
        if seconds < self._min_seconds:
            return None
        return encode_wav(pcm, self._sample_rate)

    def _on_audio(self, indata, frames, time, status) -> None:
        with self._lock:
            self._chunks.append(bytes(indata))
