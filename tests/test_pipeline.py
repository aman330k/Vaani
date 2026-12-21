import pytest

from vaani.errors import NoSpeechError, ProviderError
from vaani.lenses import get_lens
from vaani.pipeline import Pipeline


class FakeTranscriber:
    def __init__(self, text):
        self.text = text

    def transcribe(self, wav):
        return self.text


class FakeFormatter:
    def __init__(self, out=None, error=None):
        self.out, self.error, self.seen = out, error, None

    def format(self, text, lens):
        self.seen = (text, lens.name)
        if self.error:
            raise self.error
        return self.out


def test_happy_path_passes_lens_to_formatter():
    fmt = FakeFormatter(out="Hello, world.")
    result = Pipeline(FakeTranscriber(" um hello world "), fmt).run(b"x", get_lens("email"))
    assert result.final == "Hello, world."
    assert result.raw == "um hello world"
    assert result.warning is None
    assert fmt.seen == ("um hello world", "email")


def test_formatter_failure_falls_back_to_raw():
    fmt = FakeFormatter(error=ProviderError("boom"))
    result = Pipeline(FakeTranscriber("hello"), fmt).run(b"x", get_lens("plain"))
    assert result.final == "hello"
    assert "Cleanup skipped" in result.warning


def test_empty_transcript_raises_no_speech():
    with pytest.raises(NoSpeechError):
        Pipeline(FakeTranscriber("   "), FakeFormatter(out="x")).run(b"x", get_lens("plain"))
