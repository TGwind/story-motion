"""Compare three decoded AAC windows with the reconstructed mix, not visual motion."""
import argparse
import json
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np
from scipy.signal import correlate

from score import SR, make_audio


def compare(reference, decoded, pts):
    """Normalized sliding correlation with full, equal-size overlaps at every lag."""
    n = min(len(reference), len(decoded))
    radius = min(round(.35*SR), n//10)
    size = min(2*SR, (n-2*radius)//3)
    if size < SR//5:
        raise ValueError("片段太短，无法取三个独立样本")
    rows = []
    for name, at in (("start", radius), ("middle", (n-size)//2), ("end", n-radius-size)):
        target = reference[at:at+size].astype(float)
        chunk = decoded[at-radius:at+size+radius].astype(float)
        target -= target.mean()
        energy = np.cumsum(np.r_[0., chunk*chunk])
        norm = np.sqrt(np.maximum(0, energy[size:] - energy[:-size]) * (target @ target))
        corr = correlate(chunk, target, mode="valid", method="fft") / np.maximum(norm, 1e-12)
        best = int(np.argmax(corr))
        lag = best - radius
        reliable = corr[best] >= .8 and abs(lag) < radius and np.std(target) > 1e-4
        rows.append(dict(window=name, fromSec=round(at/SR, 3), toSec=round((at+size)/SR, 3),
                         correlation=round(float(corr[best]), 5),
                         offsetMs=round(1000*(lag/SR+pts), 3) if reliable else None))
    return rows


def inspect(film):
    if not film.is_absolute() or not film.is_file():
        raise ValueError("请传入成片的绝对路径")
    p = json.loads(film.with_name("timeline.json").read_text(encoding="utf-8"))
    cfg = p.get("audio") or {}
    if cfg.get("voice") or cfg.get("music") not in ("reference","calm"):
        raise ValueError("本工具只核对使用默认参考配乐且无旁白的成片")
    probe = subprocess.check_output(["ffprobe", "-v", "error", "-protocol_whitelist", "file",
        "-show_entries", "stream=codec_type,codec_name,sample_rate,start_time,duration",
        "-of", "json", str(film)])
    streams = json.loads(probe)["streams"]
    audio = next((s for s in streams if s["codec_type"] == "audio"), {})
    video = next((s for s in streams if s["codec_type"] == "video"), {})
    if not video or audio.get("codec_name") != "aac" or int(audio["sample_rate"]) != SR:
        raise ValueError("需要视频和 48 kHz AAC 音轨")
    pts = float(audio["start_time"]) - float(video["start_time"])
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "mix.wav"
        make_audio(p, film.parent, wav)
        with wave.open(str(wav)) as src:
            raw = np.frombuffer(src.readframes(src.getnframes()), "<i2")
            reference = raw.reshape(-1, 2).mean(axis=1, dtype=np.float32) / 32768
    data = subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-xerror",
        "-protocol_whitelist", "file", "-i", str(film), "-map", "0:a:0", "-ac", "1",
        "-ar", str(SR), "-f", "f32le", "pipe:1"])
    rows = compare(reference, np.frombuffer(data, "<f4"), pts)
    tolerance = 1000 / p["fps"]
    duration_err = {s["codec_type"]: round(1000*(float(s["duration"])-p["duration"]), 3)
                    for s in (audio, video)}
    ok = all(r["offsetMs"] is not None and abs(r["offsetMs"]) <= tolerance for r in rows)
    return dict(withinOneFrame=ok and max(map(abs, duration_err.values())) <= tolerance,
                frameMs=round(tolerance, 3), audioMinusVideoStartMs=round(1000*pts, 3),
                durationErrorMs=duration_err, windows=rows,
                note="正值表示成片声音较目标混音晚。空值表示匹配不足。只抽测音轨时序，未识别画面动作或评判听感。")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("film", type=Path)
    try:
        report = inspect(cli.parse_args().film)
    except (OSError, KeyError, ValueError, subprocess.CalledProcessError) as exc:
        cli.error(str(exc))
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    sys.exit(0 if report["withinOneFrame"] else 1)
