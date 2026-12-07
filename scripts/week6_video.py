# /// script
# requires-python = ">=3.12"
# dependencies = ["faster-whisper", "av", "numpy", "pillow"]
# ///
"""Speech to text for the video example of week 6 (/lectures/week-6).

    uv run scripts/week6_video.py path/to/plants.webm

The video, "Space Station Live - Cultivating Plant Growth in Space" (NASA/Johnson Space Center,
2015, public domain), is on Wikimedia Commons:
https://commons.wikimedia.org/wiki/File:Space_Station_Live_-_Cultivating_Plant_Growth_in_Space.webm
It is 73 MB, so it is not committed; download it first (the URL is in the page).

Writes, to public/data/week-6/video/:
  transcript.json   Whisper's segments: start and end in seconds, and the text
  transcript.txt    the same, one line per segment, "[mm:ss] text"
  frame-MMSS.jpg    a few stills, for the page (small JPEGs)
Whisper runs locally (faster-whisper, model "small", on the CPU); nothing is sent anywhere.
"""

import json
import sys
from pathlib import Path

import av
import numpy as np
from faster_whisper import WhisperModel

VIDEO = Path(sys.argv[1])
OUT = Path("public/data/week-6/video")
OUT.mkdir(parents=True, exist_ok=True)

# 1. Speech to text, with a timestamp for every segment
def audio(path):
    """The sound track as 16 kHz mono samples, the input Whisper expects."""
    resampler = av.AudioResampler(format="s16", layout="mono", rate=16000)
    chunks = []
    with av.open(str(path)) as container:
        for frame in container.decode(audio=0):
            for f in resampler.resample(frame):
                chunks.append(f.to_ndarray().ravel())
    return np.concatenate(chunks).astype(np.float32) / 32768


model = WhisperModel("small", device="cpu", compute_type="int8")
segments, info = model.transcribe(audio(VIDEO), language="en", beam_size=5)
rows = [{"start": round(s.start, 1), "end": round(s.end, 1), "text": s.text.strip()} for s in segments]
(OUT / "transcript.json").write_text(json.dumps(
    {"video": "Space Station Live - Cultivating Plant Growth in Space (NASA, 2015, public domain)",
     "source": "https://commons.wikimedia.org/wiki/File:Space_Station_Live_-_Cultivating_Plant_Growth_in_Space.webm",
     "whisper_model": "small", "language": info.language, "duration": round(info.duration, 1),
     "segments": rows}, indent=1, ensure_ascii=False) + "\n")
(OUT / "transcript.txt").write_text(
    "".join(f"[{int(r['start']) // 60:02d}:{int(r['start']) % 60:02d}] {r['text']}\n" for r in rows))
print(len(rows), "segments,", round(info.duration), "seconds")

# 2. A few stills: the frame nearest to each time, as small JPEGs
with av.open(str(VIDEO)) as container:
    stream = container.streams.video[0]
    for t in [60, 150]:
        container.seek(int(t / stream.time_base), stream=stream)
        frame = next(container.decode(stream))
        img = frame.to_image()
        img.thumbnail((640, 360))
        img.save(OUT / f"frame-{t // 60:02d}{t % 60:02d}.jpg", quality=80)
print("frames written")
