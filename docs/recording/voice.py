# /// script
# requires-python = ">=3.10,<3.13"
# dependencies = ["kokoro>=0.9.4", "soundfile", "numpy"]
# ///
"""Voice the recording's narration, one clip per shot.

    uv run docs/recording/voice.py                  the default voice
    uv run docs/recording/voice.py --voice am_michael

Each paragraph of narration.md is one shot. The script writes build/clips/<n>.wav and build/clips.json, which lists
each clip's length, so record.mjs holds each shot for as long as its narration runs. The voice is Kokoro-82M, an
open-weight text-to-speech model under Apache-2.0, which downloads from Hugging Face on the first run.
"""

import argparse
import json
import pathlib

import numpy as np
import soundfile as sf
from kokoro import KPipeline

HERE = pathlib.Path(__file__).parent
RATE = 24000


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--voice", default="af_heart", help="a Kokoro voice (default af_heart)")
    ap.add_argument("--speed", type=float, default=1.0)
    args = ap.parse_args()
    shots = [p.strip() for p in (HERE / "narration.md").read_text().split("\n\n") if p.strip()]
    out = HERE / "build" / "clips"
    out.mkdir(parents=True, exist_ok=True)
    pipe = KPipeline(lang_code=args.voice[0])
    clips = []
    for i, text in enumerate(shots, 1):
        audio = np.concatenate([a for _, _, a in pipe(text, voice=args.voice, speed=args.speed)])
        path = out / f"{i:02d}.wav"
        sf.write(path, audio, RATE)
        clips.append({"shot": i, "file": str(path.relative_to(HERE)), "seconds": round(len(audio) / RATE, 3)})
        print(f"shot {i}: {clips[-1]['seconds']:.1f} s")
    (HERE / "build" / "clips.json").write_text(json.dumps({"voice": args.voice, "clips": clips}, indent=1) + "\n")
    print(f"{sum(c['seconds'] for c in clips):.1f} s of narration")


if __name__ == "__main__":
    main()
