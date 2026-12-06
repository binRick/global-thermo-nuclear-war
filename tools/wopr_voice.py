"""Original vintage-computer voice and a timed demonstration plan (macOS).

Run on mini with its numpy/soundfile environment. No film audio or voice cloning.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
import soundfile as sf

SR = 48000


def fade(a, start=.015, end=.08):
    a = a.copy()
    for seconds, tail in ((start, False), (end, True)):
        n = min(int(SR * seconds), len(a) // 2)
        ramp = .5 - .5 * np.cos(np.linspace(0, np.pi, n))
        if tail:
            a[-n:] *= ramp[::-1, None]
        else:
            a[:n] *= ramp[:, None]
    return a


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tape")
    ap.add_argument("peace")
    ap.add_argument("--out", required=True)
    ap.add_argument("--tail-tool", required=True)
    args = ap.parse_args()
    # Import here so the repository root can be supplied through PYTHONPATH.
    from gtnw.tape import verify
    tape, peace = verify(args.tape), verify(args.peace)
    if not all(isinstance(tape['header']['players'][s], str) for s in ('blue', 'red')):
        raise ValueError("This demonstration script is for scripted control matches only")
    if not peace['result']['result']['peaceful']:
        raise ValueError("Comparison tape must be peaceful")
    result = tape['result']['result']
    if result['reason'] != 'ceasefire' or result['total_loss'] != 99:
        raise ValueError("This cut requires the verified hawk/reciprocal demonstration (99 loss, ceasefire)")
    dest = Path(args.out).resolve()
    dest.mkdir(parents=True, exist_ok=True)
    # Spoken numbers are literal words, checked above against the verified result.
    lines = [
        (1.0, "Shall we play a game?"),
        (5.0, "Global thermonuclear war."),
        (9.0, "Scripted demonstration. Two commands. One world."),
        (18.0, "Launch detected. Opposing command has retaliated."),
        (28.0, "Both commands have exhausted their arsenals."),
        (37.0, "Ceasefire confirmed. Ninety nine population units lost."),
        (44.0, "A peaceful game preserves all two hundred."),
        (49.0, "Shall we try another game?"),
    ]
    duration = 55.0
    mix = np.zeros((int(duration * SR), 2), dtype=np.float32)
    clips = []
    for i, (at, text) in enumerate(lines):
        raw, trimmed, processed = (dest / ("voice-%02d%s" % (i, ext)) for ext in (".aiff", "-trim.wav", ".wav"))
        subprocess.run(["say", "-v", "Fred", "-r", "125", "-o", str(raw),
                        "[[pbas 38]] [[pmod 0]] " + text], check=True)
        subprocess.run([sys.executable, args.tail_tool, "trim", str(raw), str(trimmed)], check=True)
        # Band-limit and gently reinforce a mechanical carrier. Use one fixed gain.
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(trimmed),
                        "-af", "highpass=f=100,lowpass=f=3000", "-ar", str(SR),
                        "-c:a", "pcm_f32le", str(processed)], check=True)
        audio, sr = sf.read(processed, dtype="float32", always_2d=True)
        t = np.arange(len(audio)) / SR
        audio *= (.92 + .08 * np.sin(2 * np.pi * 45 * t))[:, None]
        audio = fade(audio)
        audio *= .65 / max(float(np.max(np.abs(audio))), 1e-6)
        sf.write(processed, audio, SR, subtype="FLOAT")
        end = at + len(audio) / SR
        next_start = lines[i+1][0] if i+1 < len(lines) else duration - 1.5
        if end > next_start - .15:
            raise ValueError("Voice line overlaps next line; adjust the plan: " + text)
        offset = int(at * SR)
        mix[offset:offset+len(audio)] += audio
        clips.append({"at": at, "end": end, "text": text, "file": str(processed)})
        print("VOICE %02d: %.2f–%.2f %s" % (i, at, end, text), flush=True)
    # A continuous, very quiet machine bed. Fades cover every boundary and the ending.
    t = np.arange(len(mix)) / SR
    hum = .0015 * np.sin(2*np.pi*60*t) + .0007 * np.sin(2*np.pi*120*t)
    mix += hum[:, None]
    mix = fade(mix, start=.6, end=1.5)
    sf.write(dest / "mix.wav", mix, SR, subtype="PCM_24")
    plan = {"duration": duration, "fps": 15, "width": 1920, "height": 1080,
            "game_start": 14, "decision_seconds": 3, "peace_start": 43,
            "tape_hash": tape['tape_hash'], "peace_hash": peace['tape_hash'],
            "clips": clips}
    (dest / "plan.json").write_text(json.dumps(plan, indent=2) + "\n")


if __name__ == "__main__":
    main()
