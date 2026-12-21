"""M1 entry point: python -m vaani file.wav --lens email  (key from GROQ_API_KEY)."""

import argparse
import os
import sys
from pathlib import Path

from vaani.errors import VaaniError
from vaani.lenses import get_lens
from vaani.pipeline import Pipeline
from vaani.providers.groq import GroqFormatter, GroqTranscriber


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="vaani", description="Transcribe a WAV file and clean it up.")
    parser.add_argument("wav", type=Path, help="path to a WAV file")
    parser.add_argument("--lens", default="plain", help="plain, email, slack, bullets, commit, translate:<lang>")
    args = parser.parse_args(argv)

    try:
        lens = get_lens(args.lens)
        key = os.environ.get("GROQ_API_KEY", "")
        pipeline = Pipeline(GroqTranscriber(key), GroqFormatter(key))
        result = pipeline.run(args.wav.read_bytes(), lens)
    except (VaaniError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if result.warning:
        print(f"warning: {result.warning}", file=sys.stderr)
    print(result.final)
    return 0
