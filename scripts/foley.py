"""Deterministic frame-locked foley. Mix into the leveled music before narration."""
import math
from numbers import Integral, Real

import numpy as np


# Inharmonic modes: frequency in Hz, amplitude, decay time in milliseconds.
_MODES = {
    "wood": ((310, .68, 23), (519, .39, 19), (894, .62, 14), (1406, .36, 11),
             (2085, .24, 8), (3080, .14, 6), (4550, .09, 3)),
    "brass": ((507, .21, 29), (932, .37, 77), (1584, .37, 116), (2340, .35, 74),
              (3227, .31, 57), (4080, .21, 42), (5512, .17, 32), (7420, .14, 17)),
    "glass": ((709, .12, 18), (1615, .51, 104), (2682, .41, 78), (3886, .26, 61),
              (5120, .22, 30), (6968, .11, 22), (8960, .08, 16)),
}
_MATERIALS = ("wood", "brass", "paper", "glass")


def _noise(t, rng, low, high):
    """Soft band edges keep the contact noise from sounding like digital hiss."""
    f = np.fft.rfftfreq(len(t), t[1])
    spectrum = np.fft.rfft(rng.standard_normal(len(t)))
    spectrum *= (f*f / (low*low + f*f)) / (1 + (f/high)**4)
    x = np.fft.irfft(spectrum, len(t))
    return x / np.sqrt(np.mean(x*x))


def _strike(kind, weight, rng, rate):
    wood = kind == "wood"
    t = np.arange(round(rate * (.21 if wood else .55))) / rate
    pitch = rng.uniform(.95, 1.05) * 2**((.5-weight) * (.88 if wood else .53))
    # The surface takes more of the energy as the falling object gets heavier.
    body = np.sin(math.tau * ((168-70*weight)*t + .53*(1-np.exp(-114*t))))
    x = body * ((.26+.72*weight) if wood else (.09+.29*weight)) * np.exp(-41*t)
    x += (.24 if wood else .19) * _noise(t, rng, 270, 2950) * np.exp(-157*t)
    x += (.28 if wood else .39) * _noise(t, rng, 1600, 8400) * np.exp(-528*t)
    for i, (freq, level, ms) in enumerate(_MODES[kind]):
        hz = freq * pitch * rng.uniform(.987, 1.013)
        if hz > .46*rate:
            continue
        env = level * np.exp(-1000*t / (ms*(.89+.25*weight)))
        phase = math.tau * hz * t + rng.uniform(-1, 1)
        x += env * np.sin(phase)
        if not wood and i in (1, 2):
            # Split resonances on a thin plate or rim.
            x += .39 * env * np.sin(phase + math.tau*rng.uniform(6, 17)*t)
    x *= 1 - np.exp(-5400*t)
    # Each rebound loses energy, with less air time between successive taps.
    delay = (.036 + .044*weight) * rng.uniform(.88, 1.12)
    tap = x * np.exp(-27*t)
    bounce = {"wood": .23, "brass": .51, "glass": .13}[kind]
    for i, scale in enumerate((1, 1.56, 1.87)):
        lag = round(rate * delay * scale)
        x[lag:] += bounce * .46**i * tap[:-lag]
    return x


def _page(weight, rng, rate):
    duration = .275 + .127*weight
    t = np.arange(round(rate*duration)) / rate
    u = t/duration
    # A bending edge, a broad airy sweep, then the page slapping flat.
    bend = np.exp(-((u-.048)/.025)**2) + .85*np.exp(-((u-.68)/.049)**2)
    air = np.exp(-((u-.36)/.24)**2)
    crackle = np.zeros_like(t)
    for center in rng.uniform(.015, .79, 31):
        crackle += rng.uniform(.15, .85)*np.exp(-((u-center)/rng.uniform(.002, .013))**2)
    # The moving sheet shifts its resonances as it straightens.
    curl = np.sin(math.tau*t*(538 - 248*u))*np.exp(-((u-.4)/.22)**2)
    lift = np.exp(-((u-.235)/.117)**2)
    settle = np.exp(-((u-.749)/.12)**2)
    x = _noise(t, rng, 91, 437) * (.39*bend + .17*air) + .12*curl
    x += _noise(t, rng, 370, 940) * (.32*bend + .34*air + .32*settle)
    x += _noise(t, rng, 1100, 2200) * (.29*bend + .16*air + .25*lift + .12*crackle)
    x += _noise(t, rng, 2500, 7600) * (.14*lift + .22*crackle + .19*bend)
    return x * (1 - np.exp(-815*t))


def _number(value, label, lo=0, hi=math.inf):
    if (not isinstance(value, Real) or isinstance(value, bool)
            or not math.isfinite(value) or not lo <= value <= hi):
        raise ValueError(f"拟音参数 {label} 无效")
    return float(value)


def _prepare(events, n, fps, rate):
    if not isinstance(events, (list, tuple)):
        raise ValueError("拟音 events 应为数组")
    hits = []
    for i, e in enumerate(events):
        if not isinstance(e, dict) or e.get("material") not in _MATERIALS:
            raise ValueError(f"拟音 events[{i}] 需指定 wood、brass、paper 或 glass")
        frame = e.get("frame")
        if not isinstance(frame, Integral) or isinstance(frame, bool) or frame < 0:
            raise ValueError(f"拟音 events[{i}].frame 需为非负整数")
        pos = round(int(frame)*rate/fps)
        if pos >= n:
            raise ValueError(f"拟音 events[{i}].frame 超出音轨范围")
        w = _number(e.get("weight", .5), f"events[{i}].weight", 0, 1)
        pan = _number(e.get("pan", 0), f"events[{i}].pan", -1, 1)
        gain = _number(e.get("gain", 1), f"events[{i}].gain")
        if gain:
            hits.append((pos, e["material"], w, pan, gain))
    return sorted(hits)


def _protect(music, bus, rate):
    """Look ahead one block. Attenuate only the foley around overloads."""
    hop = round(rate*.005)
    # Only inspect samples that could clip, avoiding full-length float64 buffers.
    rows, cols = np.nonzero((np.abs(bus) > .52) | ((np.abs(music+bus) > .84) & (bus != 0)))
    if not len(rows):
        return
    fx = bus[rows, cols]
    ceiling = np.clip(.84 - np.sign(fx)*music[rows, cols], 0, .52)
    gains = np.ones(len(bus)//hop+2)
    np.minimum.at(gains, rows//hop, ceiling/np.abs(fx))
    gains[1:] = np.minimum(gains[1:], gains[:-1])
    for i in np.flatnonzero(gains[:-1] + gains[1:] < 2):
        span = bus[i*hop:(i+1)*hop]
        span *= np.linspace(gains[i], gains[i+1], len(span), endpoint=False)[:, None]


def add_foley(mix, events, fps, sample_rate=48000):
    """Add contacts in place. Events are absolute video frames, zero gain mutes."""
    if (not isinstance(mix, np.ndarray) or mix.ndim != 2 or mix.shape[1] != 2
            or mix.dtype != np.float32 or not mix.flags.writeable or not np.isfinite(mix).all()):
        raise ValueError("拟音需要可写的双声道 float32 音轨")
    fps = _number(fps, "fps")
    if not fps or not isinstance(sample_rate, Integral) or sample_rate < 8000:
        raise ValueError("拟音需要正帧率和至少 8000 Hz 的整数采样率")
    rate = int(sample_rate)
    hits = _prepare(events, len(mix), fps, rate)
    report = dict(count=len(hits), materials={}, peak=0., maxDuckDb=0., limited=0, warnings=[])
    if not hits:
        return report
    bus = np.zeros_like(mix)
    duck = np.zeros(len(mix), np.float32)
    starts = np.array([h[0] for h in hits])
    power = np.cumsum([0.] + [((.48+.52*w)*min(g, 1))**2 for _, _, w, _, g in hits])
    for index, (pos, kind, weight, pan, gain) in enumerate(hits):
        counts = report["materials"]
        counts[kind] = counts.get(kind, 0) + 1
        left, right = np.searchsorted(starts, [pos-.064*rate, pos+.064*rate])
        # Simultaneous impacts share the same surface impulse and add coherently.
        first, stop = np.searchsorted(starts, [pos, pos+1])
        load = max(1., math.sqrt(power[right]-power[left]), (power[stop]-power[first])**.75)
        if load > 1.0001 or gain > 2:
            report["limited"] += 1
        strength = min(gain, 2) / load
        rng = np.random.default_rng([pos, _MATERIALS.index(kind), index-int(first)])
        paper = kind == "paper"
        x = _page(weight, rng, rate) if paper else _strike(kind, weight, rng, rate)
        direct = x.copy()
        for delay, level in ((.0073, .079), (.017, -.052), (.0287, .038)):
            lag = round(rate*delay)
            x[lag:] += level*direct[:-lag]
        bed = mix[pos:pos+round(rate*.12)]
        rms = np.clip(np.sqrt(np.mean(bed*bed)), .065, .2)
        target = (.032 + .34*rms) * (.49+.61*weight)
        target *= {"wood": 1.16, "paper": .79, "brass": .73, "glass": .62}[kind]
        ref = x[:round(rate*(.14 if paper else .028))]
        x *= min(target/np.sqrt(np.mean(ref*ref)), .39/np.max(np.abs(x))) * strength
        x = x[:len(mix)-pos]
        fade = min(round(.012*rate), len(x))
        x[-fade:] *= np.linspace(1, 0, fade)
        span = bus[pos:pos+len(x)]
        span[:, 0] += x*math.sqrt(1-pan)
        span[:, 1] += x*math.sqrt(1+pan)
        # Take the deepest overlapping dip, never multiply dips together.
        begin = max(0, pos-round(.009*rate))
        hold = .161 if paper else .039
        end = min(len(mix), pos+round((hold+.135)*rate))
        t = (np.arange(begin, end)-pos) / rate
        u = np.clip(np.minimum(1+t/.009, 1-(t-hold)/.135), 0, 1)
        dip = (.08+.12*weight) * min(gain, 1) * u*u*(3-2*u)
        np.maximum(duck[begin:end], dip, out=duck[begin:end])
    mix *= (1-duck)[:, None]
    _protect(mix, bus, rate)
    mix += bus
    report["peak"] = round(float(np.max(np.abs(bus))), 5)
    report["maxDuckDb"] = round(-20*math.log10(1-float(duck.max())), 3)
    return report
