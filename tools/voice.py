"""Narration for a reel: Supertonic 3, male voice 5.
Usage: python tools/voice.py reels/<name>   ->  out/<name>/voice.wav, times.json"""
import json, sys, tarfile, urllib.request
from pathlib import Path
import numpy as np, soundfile as sf, sherpa_onnx

ROOT = Path(__file__).resolve().parent.parent
MODEL = "sherpa-onnx-supertonic-3-tts-int8-2026-05-11"
URL = f"https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/{MODEL}.tar.bz2"
VOICE = 9  # "voice 5"


def load():
    d = ROOT / "models" / MODEL
    if not d.exists():
        d.parent.mkdir(exist_ok=True)
        archive = d.parent / "model.tar.bz2"
        urllib.request.urlretrieve(URL, archive)
        with tarfile.open(archive) as t:
            t.extractall(d.parent, filter="data")
        archive.unlink()
    p = lambda n: str(d / n)
    return sherpa_onnx.OfflineTts(sherpa_onnx.OfflineTtsConfig(model=sherpa_onnx.OfflineTtsModelConfig(
        supertonic=sherpa_onnx.OfflineTtsSupertonicModelConfig(
            duration_predictor=p("duration_predictor.int8.onnx"), text_encoder=p("text_encoder.int8.onnx"),
            vector_estimator=p("vector_estimator.int8.onnx"), vocoder=p("vocoder.int8.onnx"),
            tts_json=p("tts.json"), unicode_indexer=p("unicode_indexer.bin"), voice_style=p("voice.bin")),
        num_threads=2)))


def main(reel):
    reel = Path(reel)
    script = json.loads((reel / "script.json").read_text())
    out = ROOT / "out" / reel.name
    out.mkdir(parents=True, exist_ok=True)
    tts = load()
    audio, times, t = [], [], 0.0
    for line in script["lines"]:
        g = sherpa_onnx.GenerationConfig()
        g.sid, g.speed, g.num_steps = VOICE, 1.0, 24
        g.extra["lang"] = "en"
        r = tts.generate(line["say"], g)
        a, sr = np.array(r.samples, np.float32), r.sample_rate
        loud = np.flatnonzero(np.abs(a) > .02 * np.abs(a).max())  # trim silence
        a = a[max(loud[0] - int(.03 * sr), 0):loud[-1] + int(.12 * sr)]
        n = int(.01 * sr)
        a[:n] *= np.linspace(0, 1, n)
        a[-n:] *= np.linspace(1, 0, n)
        pause = line.get("pause", .3)
        speech = len(a) / sr
        times.append(dict(text=line["say"], start=t, speech=speech, end=t + speech + pause))
        audio += [a, np.zeros(int(pause * sr), np.float32)]
        t += speech + pause
    x = np.concatenate(audio)
    sf.write(out / "voice.wav", x / np.abs(x).max() * .9, sr)
    (out / "times.json").write_text(json.dumps(times, indent=1))
    print(f"{len(times)} lines, {t:.1f} s")
    if t < 45:
        sys.exit("Too short: reels must be at least 45 seconds. Add lines to the script.")


if __name__ == "__main__":
    main(sys.argv[1])
