"""M2 demo: hold Right Option, speak, release. python -m vaani.live

With GROQ_API_KEY set, the clip is transcribed and cleaned; otherwise only its size is shown.
"""

import argparse
import os
import sys
import threading

from vaani import hotkey
from vaani.audio import Recorder
from vaani.errors import VaaniError
from vaani.lenses import get_lens
from vaani.pipeline import Pipeline
from vaani.providers.groq import GroqFormatter, GroqTranscriber


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="vaani.live", description="Hold Right Option to dictate.")
    parser.add_argument("--lens", default="plain")
    args = parser.parse_args(argv)

    try:
        lens = get_lens(args.lens)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    key = os.environ.get("GROQ_API_KEY", "")
    pipeline = Pipeline(GroqTranscriber(key), GroqFormatter(key)) if key else None
    recorder = Recorder()
    busy = threading.Lock()  # one dictation at a time (D10)

    def handle(wav: bytes) -> None:
        try:
            if pipeline is None:
                print(f"recorded {len(wav)} bytes (set GROQ_API_KEY to transcribe)")
                return
            result = pipeline.run(wav, lens)
            if result.warning:
                print(f"warning: {result.warning}", file=sys.stderr)
            print(result.final)
        except VaaniError as exc:
            print(f"error: {exc}", file=sys.stderr)
        finally:
            busy.release()

    recording = False  # True only for a press that won the busy lock

    def on_start() -> None:
        nonlocal recording
        if busy.acquire(blocking=False):
            recording = True
            print("listening...")
            recorder.start()

    def on_end() -> None:
        nonlocal recording
        if not recording:  # press was ignored (busy), so ignore its release too
            return
        recording = False
        wav = recorder.stop()
        if wav is None:
            print("too short, ignored")
            busy.release()
            return
        threading.Thread(target=handle, args=(wav,), daemon=True).start()

    print("Hold Right Option to talk. Ctrl+C to quit.")
    listener = hotkey.listen(on_start, on_end)
    try:
        listener.join()
    except KeyboardInterrupt:
        listener.stop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
