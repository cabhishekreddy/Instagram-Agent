"""Mix earshot sound effects under the narration.
Usage: python tools/sounds.py reels/<name>   ->  out/<name>/mix.wav  (run voice.py first)

In script.json:
  "sound": "huge boom"                      plays when that line starts
  "ambience": [{"want": "ocean waves", "from": 5, "to": 8, "gain": 0.3}]  (line numbers, from 1)"""
import json, subprocess, sys
from pathlib import Path
import numpy as np, soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
SR = 48000


def make(want, path, dur=None):
    cmd = [sys.executable, "-m", "earshot", "make", want, "-o", str(path), "--seed", "7"]
    if dur:
        cmd += ["--dur", f"{dur:.2f}"]
    subprocess.run(cmd, check=True)
    x, sr = sf.read(path, dtype="float32", always_2d=True)
    assert sr == SR, f"{path}: {sr} Hz"
    x = x.mean(axis=1)
    return x / max(np.abs(x).max(), 1e-6)


def main(reel):
    reel = Path(reel)
    script = json.loads((reel / "script.json").read_text())
    out = ROOT / "out" / reel.name
    times = json.loads((out / "times.json").read_text())
    total = times[-1]["end"]
    bed = np.zeros(int(total * SR), np.float32)

    def add(x, at, gain):
        i = int(at * SR)
        n = max(min(len(x), len(bed) - i), 0)
        bed[i:i + n] += x[:n] * gain

    for k, line in enumerate(script["lines"]):
        if line.get("sound"):
            add(make(line["sound"], out / f"fx{k}.wav"), times[k]["start"], line.get("gain", .3))
    for k, amb in enumerate(script.get("ambience", [])):
        a, b = times[amb["from"] - 1]["start"], times[amb["to"] - 1]["end"]
        x = make(amb["want"], out / f"amb{k}.wav")
        x = np.tile(x, int((b - a) * SR / len(x)) + 1)[:int((b - a) * SR)]
        f = int(min(.4, (b - a) / 2) * SR)
        x[:f] *= np.linspace(0, 1, f)
        x[-f:] *= np.linspace(1, 0, f)
        add(x, a, amb.get("gain", .2))
    sf.write(out / "bed.wav", bed, SR)
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-i", str(out / "voice.wav"), "-i", str(out / "bed.wav"),
        "-filter_complex",
        "[0:a]aresample=48000,highpass=f=65[v];[v][1:a]amix=inputs=2:duration=longest:normalize=0,"
        "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]",
        "-map", "[a]", "-ac", "2", str(out / "mix.wav")], check=True)
    print("wrote", out / "mix.wav")


if __name__ == "__main__":
    main(sys.argv[1])
