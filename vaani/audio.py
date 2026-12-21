"""Mic capture into RAM. Audio is never written to disk."""

import io
import math
import threading
import wave
from array import array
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


def list_input_devices() -> list[str]:
    """Names of available microphones."""
    import sounddevice

    return [d["name"] for d in sounddevice.query_devices() if d["max_input_channels"] > 0]


def _rms_level(pcm: bytes) -> float:
    """Loudness of an int16 chunk as 0..1 (boosted so normal speech fills the meter)."""
    samples = array("h", pcm[: len(pcm) // BYTES_PER_SAMPLE * BYTES_PER_SAMPLE])
    if not samples:
        return 0.0
    rms = math.sqrt(sum(s * s for s in samples) / len(samples))
    return min(1.0, rms / 32768 * 6)


class Recorder:
    """start() opens the mic; stop() returns WAV bytes, or None if too short."""

    def __init__(
        self,
        stream_factory: Callable | None = None,
        sample_rate: int = config.SAMPLE_RATE,
        min_seconds: float = config.MIN_RECORDING_SECONDS,
        device: str | None = None,
    ) -> None:
        self._factory = stream_factory or self._open_default
        self._sample_rate = sample_rate
        self._min_seconds = min_seconds
        self.device = device  # microphone name; None = system default
        self.level = 0.0  # latest loudness 0..1, read by the UI
        self._chunks: list[bytes] = []
        self._lock = threading.Lock()
        self._stream = None

    def _open_default(self, callback):
        import sounddevice  # imported lazily so tests don't need PortAudio

        return sounddevice.RawInputStream(
            samplerate=self._sample_rate, channels=1, dtype="int16",
            device=self.device, callback=callback,
        )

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
        self.level = 0.0
        with self._lock:
            pcm = b"".join(self._chunks)
            self._chunks = []
        seconds = len(pcm) / (BYTES_PER_SAMPLE * self._sample_rate)
        if seconds < self._min_seconds:
            return None
        return encode_wav(pcm, self._sample_rate)

    def _on_audio(self, indata, frames, time, status) -> None:
        chunk = bytes(indata)
        self.level = _rms_level(chunk)
        with self._lock:
            self._chunks.append(chunk)
