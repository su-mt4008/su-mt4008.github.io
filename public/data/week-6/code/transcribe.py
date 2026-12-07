# On your own laptop:  uv add faster-whisper av numpy
import json

import av
import numpy as np
from faster_whisper import WhisperModel


def audio(path):
    """The sound track as 16 kHz mono samples, the input Whisper expects."""
    resampler = av.AudioResampler(format="s16", layout="mono", rate=16000)
    chunks = []
    with av.open(path) as container:
        for frame in container.decode(audio=0):
            for f in resampler.resample(frame):
                chunks.append(f.to_ndarray().ravel())
    return np.concatenate(chunks).astype(np.float32) / 32768


model = WhisperModel("small", device="cpu", compute_type="int8")   # downloaded once, about 500 MB
segments, info = model.transcribe(audio("data/raw/plants.webm"), language="en")
rows = [{"start": s.start, "end": s.end, "text": s.text.strip()} for s in segments]
with open("data/transcript.json", "w") as f:
    json.dump(rows, f, indent=1)
