"""Offline, deterministic stereo scoring. Paths resolve from the project's directory."""
import math
import subprocess
import wave
from pathlib import Path

import numpy as np

SR = 48000
TAU = 2 * math.pi
# Root + close voicings. The high voice supplies the motif, the low voice anchors cuts.
PROGRESSIONS = {
    "wonder": [(38, 57, 62, 64, 65, 69), (34, 53, 57, 60, 62, 65),
               (41, 53, 57, 60, 64, 67), (36, 55, 60, 62, 64, 67)],
    "drama": [(38, 53, 57, 62, 64, 65), (34, 53, 55, 58, 62, 65),
              (31, 50, 55, 58, 62, 65), (33, 52, 57, 60, 64, 69)],
    "pulse": [(36, 52, 55, 60, 62, 67), (43, 55, 59, 62, 64, 69),
              (33, 52, 57, 60, 64, 67), (41, 53, 57, 60, 64, 69)],
}


def _decode(base, name, limit, offset=0):
    path = (Path(base) / name).resolve()
    if not path.is_file():
        raise FileNotFoundError(path)
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-protocol_whitelist", "file",
           "-ss", str(offset), "-i", str(path), "-map", "0:a:0", "-t", str(limit),
           "-ac", "2", "-ar", str(SR), "-f", "f32le", "pipe:1"]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode or not r.stdout:
        raise ValueError(f"无法读取音频 {path.name}，请核对文件或起点。{r.stderr.decode(errors='replace')[:300]}")
    x = np.frombuffer(r.stdout, dtype="<f4").reshape(-1, 2).copy()
    if not np.isfinite(x).all() or np.max(np.abs(x)) < 1e-6:
        raise ValueError(f"{path.name} 无有效声音")
    return x


def _rms(x):
    return float(np.sqrt(np.mean(x * x)))


def _add(out, time, values, pan=0):
    """Equal-power panning with boundary clipping."""
    pos = round(time * SR)
    start, end = max(0, pos), min(len(out), pos + len(values))
    if end > start:
        sig = values[start - pos:end - pos]
        out[start:end, 0] += sig * math.sqrt(1 - pan)
        out[start:end, 1] += sig * math.sqrt(1 + pan)


def _t(seconds):
    return np.arange(round(seconds * SR), dtype=np.float32) / SR


def _bell(out, time, pitch, gain, pan, beat):
    t = _t(1.8)
    phase = TAU * 440 * 2 ** ((pitch - 69) / 12) * t
    tone = np.sin(phase) + .34 * np.sin(phase * 2.003) * np.exp(-4*t)
    tone += .11 * np.sin(phase * 4.018) * np.exp(-11*t)
    tone *= gain * np.exp(-3.7*t) * (1 - np.exp(-260*t))
    _add(out, time, tone, pan)
    _add(out, time + beat * .75, tone * .2, -pan)
    _add(out, time + beat * 1.5, tone * .08, pan)


def _thump(out, time, gain):
    t = _t(.52)
    x = np.sin(TAU * (54*t + 1.4 * (1 - np.exp(-72*t))))
    _add(out, time, gain * x * np.exp(-11*t) * (1 - np.exp(-800*t)))


def _compose(out, bpm, mood, cues=None):
    b = 60 / bpm
    chords = PROGRESSIONS[mood]
    rng = np.random.default_rng(143)
    # The two public presets follow their cue sheets including pickup and loop drift.
    bars = [c["time"] for c in cues[::4]] if cues else np.arange(0, len(out)/SR, 4*b)
    for i, at in enumerate(bars):
        notes = chords[i % len(chords)]
        t = _t(4*b + .65)
        env = np.minimum(1, t/.32) * np.clip(1 - (t - 4*b)/.65, 0, 1)
        # Slightly detuned stereo pad, with a moving overtone and a legato release.
        for j, pitch in enumerate(notes[:5]):
            hz = 440 * 2 ** ((pitch - 69) / 12)
            phase = TAU * hz * t
            amp = (.18 if j == 0 else .066) * env
            amp *= .89 + .11*np.sin(TAU*.29*t + j)
            sheen = (.13 + .12*np.sin(t*TAU/(b*4))) * np.sin(3*phase)
            _add(out, at, amp * (np.sin(phase) + .19*np.sin(2*phase) + sheen), (0, -.5, .32, -.3, .5)[j])
            _add(out, at, .46*amp*np.sin(phase*1.002), (0, .55, -.44, .2, -.35)[j])
        motif = ((4, 5, 3), (5, 4, 2), (3, 4, 5), (4, 3, 1))[i % 4]
        for j, note in enumerate(motif):
            d = (0, 1.5, 2.5)[j]
            if mood == "drama" and j == 1:
                continue
            _bell(out, at + d*b, notes[note] + (0 if mood == "drama" else 12),
                  (.21, .12, .17)[j], (-.32, .24, .12)[j], b)
        if mood == "pulse" or i % 4 == 2:
            _bell(out, at + 3.5*b, notes[2]+12, .11, .4, b)
        if cues:
            for j, cue in enumerate(cues[4*i:4*i+4]):
                if mood == "wonder" and j % 2 and not cue["accent"]:
                    continue
                strength = .52 + .48*cue["strength"] + .18*cue["accent"]
                _thump(out, cue["time"], (.14 if mood=="wonder" else .37)*strength)
        else:
            for d in (range(4) if mood == "pulse" else (0, 2)):
                _thump(out, at + b*d, .18 if mood == "wonder" else .34)
        if mood == "wonder":
            # A wash of surf between phrases.
            wind = np.convolve(rng.standard_normal(len(t)), np.hanning(44)/8, "same")
            _add(out, at, .017*wind*np.sin(math.pi*t/(4*b+.65))**2, (-1)**i*.54)
    # Quiet, decorrelated reflections. Process only the score, not the voice.
    for ms, gain in ((47, .11), (93, .095), (156, .072), (247, .05), (391, .03)):
        lag = round(SR * ms / 1000)
        out[lag:] += gain * out[:-lag, ::-1]


def _effects(out, shots, b):
    rng = np.random.default_rng(37)
    for shot in shots:
        at, fx = shot["start"], shot.get("sfx", "none")
        if fx == "hit":
            _thump(out, at, .27)
        elif fx == "tick":
            t = _t(.08)
            _add(out, at, .11*np.sin(TAU*1050*t)*np.exp(-98*t))
        elif fx == "chime":
            _bell(out, at, 81, .112, -.15, b)
            _bell(out, at+.095, 88, .085, .24, b)
        elif fx == "sweep":
            t = _t(.55)
            air = np.convolve(rng.standard_normal(len(t)), np.hanning(36)/7, "same")
            x = .085 * air * np.sin(math.pi*t/.55)**2
            _add(out, at-.25, x, -.31)
            _add(out, at-.232, x, .44)
        elif fx != "none":
            raise ValueError(f"未定义的音效 {fx}")


def make_audio(project, base, dest):
    """Produce a 48 kHz stereo PCM WAV and JSON-serializable audit data."""
    cfg = project.get("audio") or {}
    music, voice = cfg.get("music", "synth"), cfg.get("voice")
    seconds = float(project["duration"])
    bpm, offset = float(project.get("bpm", 100)), float(cfg.get("offset", 0))
    mood = cfg.get("mood", "wonder")
    if not (0 < seconds and 1 <= bpm <= 600 and offset >= 0 and math.isfinite(seconds + offset)):
        raise ValueError("需有效时长、正 BPM 和非负音乐起点")
    n = round(SR * seconds)
    mix = np.zeros((n, 2), np.float32)
    notes = []
    if music in ("reference","calm"):
        import beats
        if project.get("musicSource") == "procedural":
            import hashlib
            mapping = beats.ASSETS[music][1]
            if hashlib.sha256(mapping.read_bytes()).hexdigest() != project["musicHash"]:
                raise ValueError("节拍表和分镜版本不同，请重新编排时间线")
            _compose(mix, bpm, "wonder" if music=="calm" else "pulse", project["cues"])
        else:
            mix[:]=beats.mix_track(_decode, project, SR, n)
    elif music == "synth":
        if mood not in PROGRESSIONS:
            raise ValueError("mood 可选 wonder、drama、pulse")
        _compose(mix, bpm, mood)
    elif music != "none":
        x = _decode(base, music, seconds, offset)
        if len(x) < n:
            # Loop with a short overlap. Fade only the joins, never the narration.
            overlap = min(len(x)//4, int(.09*SR))
            if overlap < 2:
                raise ValueError("音乐片段过短，请检查起点")
            notes.append("外部配乐短于画面，已以交叉淡化方式循环")
            fade = np.linspace(0, 1, overlap, dtype=np.float32)[:, None]
            x[:overlap] *= fade
            x[-overlap:] *= 1-fade
            for at in range(0, n, len(x)-overlap):
                mix[at:at+len(x)] += x[:n-at]
        else:
            mix[:] = x
    target, limit = (.076,.52) if voice or music not in ("reference","calm") else ((.148,.75) if music=="calm" else (.194,.82))
    mix *= min(target/max(_rms(mix), 1e-6),limit/max(1e-6,float(np.max(np.abs(mix)))))
    if cfg.get("fx", True):
        _effects(mix, project["shots"], 60/bpm)
    for scene in project["shots"]:
        db = scene.get("musicDipDb",0)
        if not db:continue
        if not 0<db<=18:raise ValueError("musicDipDb 只接受 0–18 dB")
        start, stop = round(SR*scene["start"]), round(SR*scene["end"])
        window = np.ones(stop-start, np.float32)
        L=min(len(window)//2,int(SR*.32))
        if L:
            window[:L]=np.linspace(0,1,L)
            window[-L:]=window[:L][::-1].copy()
        mix[start:stop] *= (1-window[:,None]*(1-10**(-db/20)))
    foley = None
    if project.get("events") and cfg.get("foley",True):
        from foley import add_foley
        foley = add_foley(mix, project["events"], project["fps"], SR)
        notes.extend(foley["warnings"])
        for e in project["events"]:
            if e.get("resonance")=="rumble":
                t=_t(1.72)
                tone=np.sin(TAU*(42*t+1.31*(1-np.exp(-48*t))))*.19*np.exp(-3.1*t)
                noise=np.random.default_rng(69).standard_normal(len(t))
                tail=np.convolve(noise,np.hanning(126)/16,"same")*.135*np.exp(-2.55*t)
                _add(mix,e["frame"]/project["fps"],(tone+tail)*np.minimum(1,t*440),e.get("pan",0))
    fade = min(n//2, int(.35*SR))
    if fade:
        mix[:min(fade, 600)] *= np.linspace(0, 1, min(fade, 600))[:, None]
        mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
    if voice:
        speech = _decode(base, voice, seconds + 1)
        if len(speech) > n:
            if len(speech)-n > SR*.05 or np.max(np.abs(speech[n:])) > .001:
                raise ValueError("旁白长于影片，请延长画面或先调整旁白时长")
            notes.append("已略去旁白末端不足 50 毫秒的编码静音")
            speech = speech[:n]
        hop = SR//40
        levels = np.array([_rms(speech[i:i+hop]) for i in range(0, len(speech), hop)])
        ref = max(1e-6, np.percentile(levels[levels > levels.max()*.04], 68))
        speech *= min(.14/ref, .78/np.max(np.abs(speech)))
        active = np.pad((levels > ref*.07).astype(float), (7, 15))
        duck = np.convolve(active, np.ones(11), "same").clip(0, 1)
        duck = np.convolve(duck, np.ones(7)/7, "same")
        for i, depth in enumerate(duck[4:]):
            mix[i*hop:(i+1)*hop] *= 1 - .78 * depth
        mix[:len(speech)] += speech
    peak = float(np.max(np.abs(mix)))
    mix *= .84/max(.84, peak)
    with wave.open(str(dest), "wb") as f:
        f.setparams((2, 2, SR, n, "NONE", "not compressed"))
        f.writeframes((mix * 32767).astype("<i2").tobytes())
    return {"music": music if music in ("none", "synth","reference","calm") else "file",
            "source": project.get("musicSource", music if music in ("none","synth") else "file"),
            "foley": foley, "voice": bool(voice), "peak": round(min(.84, peak), 4),
            "rms": round(_rms(mix), 5), "warnings": notes}
