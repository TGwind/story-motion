"""Local reference and export inspection. Peaks, rhythm and changes are screening signals."""
import argparse
import json
import math
from fractions import Fraction
from pathlib import Path
import subprocess as sp

import numpy as np
from scipy import signal
from scipy.ndimage import gaussian_filter1d

FF = ["ffmpeg", "-nostdin", "-v", "error", "-protocol_whitelist", "file,pipe"]
HZ = 200
LIMIT = 1800


def chunks(path, stream, duration, args, size):
    cmd = FF + ["-i", str(path), "-map", f"0:{stream['index']}", "-t", str(duration), *args, "-"]
    with sp.Popen(cmd, stdout=sp.PIPE) as p:
        while True:
            buf = p.stdout.read(size)
            if not buf:
                break
            yield buf
        if p.wait():
            raise ValueError("无法完整解码输入流")


def spans(mask, fps, minimum):
    edges = np.flatnonzero(np.diff(np.r_[False, mask, False]))
    return [[round(a/fps, 3), round(b/fps, 3)] for a, b in edges.reshape(-1, 2)
            if b - a >= minimum * fps]


def scan_video(path, stream, duration, aspect, fps):
    h, w = (90, 160) if aspect >= 1 else (160, 90)
    rate = min(30., max(fps, 1.))
    args = ["-vf", f"fps={rate},scale={w}:{h}:flags=area", "-pix_fmt", "gray", "-f", "rawvideo"]
    changes, black, still = [], [], []
    last = anchor = None
    prev = 0.
    for i, raw in enumerate(chunks(path, stream, duration, args, w*h)):
        frame = np.frombuffer(raw, np.uint8).astype(np.int16)
        black.append(frame.mean() < 9 and np.count_nonzero(frame > 24) < w*h*.0005)
        if last is None:
            last = anchor = frame
        mad = float(np.abs(frame-last).mean())
        score = min(mad, abs(mad-prev))
        if score > 8:
            change = (i/rate, score)
            if changes and change[0] - changes[-1][0] < .12:
                changes[-1] = max(changes[-1], change, key=lambda x: x[1])
            else:
                changes.append(change)
        frozen = mad < .28 and np.abs(frame-anchor).mean() < 1.2
        still.append(frozen)
        if not frozen:
            anchor = frame
        prev, last = mad, frame
    if not black:
        raise ValueError("未解码出可分析的画面")
    cuts = [round(t, 3) for t, _ in changes]
    return dict(sample_fps=round(rate, 4), change_candidates_s=cuts,
                change_count=len(cuts), changes_first3s=sum(t < 3 for t in cuts),
                median_interval_s=round(float(np.median(np.diff(cuts))), 3) if len(cuts)>1 else None,
                near_black_s=spans(black, rate, .16), low_motion_s=spans(still, rate, 2.5))


def scan_audio(path, stream, duration):
    if stream is None:
        return dict(present=False), None
    channels = min(2, int(stream["channels"]))
    args = ["-ar", "48000", "-ac", str(channels), "-f", "f32le"]
    sos = signal.butter(3, [30, 165], fs=48000, btype="bandpass", output="sos")
    state = np.zeros((len(sos), 2))
    envelopes, peak, count, hot, energy = [], 0., 0, 0, 0.
    for raw in chunks(path, stream, duration, args, channels*48000*4*4):
        sound = np.frombuffer(raw, "<f4").reshape(-1, channels)
        level = np.abs(sound)
        peak = max(peak, float(level.max()))
        count += sound.size
        hot += int(np.count_nonzero(level >= .999))
        energy += float(np.sum(sound**2, dtype=np.float64))
        bass, state = signal.sosfilt(sos, sound.mean(axis=1), zi=state)
        n = len(sound) // 240 * 240
        if n:
            envelopes.append(np.stack([np.mean(a[:n].reshape(-1, 240)**2, axis=1)
                                       for a in (bass, level.max(axis=1))]))
    if not envelopes:
        return dict(present=True, silent=True), None
    env = np.concatenate(envelopes, axis=1)
    db = lambda x: round(20*math.log10(max(x, 1e-6)), 2)
    summary = dict(present=True, peak_dbfs=db(peak), rms_dbfs=db(math.sqrt(energy/count)),
                   hot_fraction=round(hot/count, 7), silent=peak < .001,
                   near_silence_s=spans(env[1] < 1e-6, HZ, 2))
    return summary, env


def reference_grid(path, stream, span, start, cuts):
    """Match exact compressed AAC payloads only. A cut or a new encode falls back to estimation."""
    if not stream or stream.get("codec_name")!="aac" or span>LIMIT-1:return
    import beats
    def payload(f,which):
        return sp.check_output(FF+["-i",str(f),"-map",which,"-c:a","copy","-f","hash",
                                   "-hash","sha256","pipe:1"]).strip()
    try:
        duration=float(stream.get("duration") or span)
        if not 150<duration<235:return
        sig=payload(path,f"0:{stream['index']}")
        for music,(audio,mapping) in beats.ASSETS.items():
            if not audio.is_file() or not mapping.is_file() or sig!=payload(audio,"0:a:0"):continue
            data=json.loads(mapping.read_text(encoding="utf-8"))
            import hashlib
            if hashlib.sha256(audio.read_bytes()).hexdigest()!=data["sha256"]:continue
            times=[round(t+start,5) for t,_,_ in data["rows"] if 0<=t+start<span]
            if not times:return
            grid=dict(bpm=data["bpm"],music=music,source="reference_map",confidence="matched",
                      offset_s=times[0],beats_s=times)
            if "phaseReset" in data:grid["phase_reset_s"]=round(data["phaseReset"]+start,5)
            errors=[min(abs(t-x) for t in times) for x in cuts if times[0]<=x<=times[-1]]
            if errors:grid["median_change_to_grid_ms"]=round(float(np.median(errors))*1000,1)
            return grid
    except (ValueError,OSError,KeyError,sp.SubprocessError):
        return None


def rhythm(env, bpm, duration, start, cuts):
    result = dict(bpm=bpm, source="manual" if bpm else "unavailable",
                  confidence="unavailable", offset_s=None, beats_s=[])
    if env is None or env.shape[1] < 3*HZ or env.max() < 1e-6:
        return result
    # Combine the bass envelope and positive energy changes. Silence has no phase.
    bass, full = np.sqrt(gaussian_filter1d(env, 2, axis=1))
    onset = np.maximum(0., np.diff(full, prepend=full[0]))
    norm = lambda x: (x - x.mean()) / max(x.std(), 1e-7)
    x = norm(bass) + .75*norm(onset)
    ac = signal.correlate(x, x, mode="full", method="fft")[len(x)-1:]
    ac /= max(ac[0], 1e-6)
    if not bpm:
        lags = np.arange(int(HZ*60/180), HZ)
        merit = ac[lags] + .48*ac[lags*2] + .2*ac[lags*3]
        lag = int(lags[merit.argmax()])
        left, mid, right = ac[lag-1:lag+2]
        shift = np.clip(.5*(right-left)/max(2*mid-left-right, 1e-7), -.5, .5)
        bpm = round(float(60*HZ/(lag+shift)), 2)
        result.update(bpm=bpm, source="estimate")
    period = 60*HZ/bpm
    score = float(ac[round(period)])
    result.update(periodicity=round(score, 3), confidence="high" if score>.48 else "medium" if score>.24 else "low")
    weight = norm(onset) + .5*norm(np.maximum(0, np.diff(bass, prepend=bass[0])))
    bins = ((np.arange(len(x)) % period) / period * 100).astype(int).clip(0,99)
    support = gaussian_filter1d(np.bincount(bins, weights=weight, minlength=100), 3, mode="wrap")
    if support.max() < 1e-5 or (score < .08 and result["source"] == "estimate"):
        result.update(offset_s=None)
        return result
    step = period/HZ
    offset = (start + support.argmax()/100 * step) % step
    beats = np.arange(offset, min(duration, start + len(x)/HZ), step)
    result.update(offset_s=round(float(offset), 4),
                  beats_s=np.round(beats[beats >= max(start, 0)], 4).tolist())
    if cuts:
        times = np.array(cuts)
        times = times[(times>=start) & (times < start + len(x)/HZ)]
        if times.size:
            deltas = np.abs((times-offset+step/2) % step - step/2)
            result["median_change_to_grid_ms"] = round(float(np.median(deltas))*1000, 1)
    return result


# Compact bitmap timecodes keep contact sheets independent of OS fonts and drawtext.
DIGITS = dict(zip("0123456789:.", ["75557","26227","71747","71717","55711","74717",
                                   "74757","71111","75757","75717","02020","00002"]))


def contact(path, stream, duration, aspect, fps, dest):
    wide = aspect >= 1
    w,h,cols = (440,248,3) if wide else (240,426,4)
    page = np.zeros(((12//cols)*(h+34), cols*(w+6), 3), np.uint8)
    page[:] = [13,21,29]
    stop = max(0., duration - max(.1, 1/fps))
    times = np.r_[0., .65, 2., np.linspace(3., stop, 9)] if stop>7 else np.linspace(0., stop, 12)
    filt = f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2"
    for i,t in enumerate(times):
        cmd = FF + ["-ss", str(t), "-i", str(path), "-map", f"0:{stream['index']}",
                    "-frames:v", "1", "-vf", filt, "-pix_fmt", "rgb24", "-f", "rawvideo", "-"]
        raw = sp.check_output(cmd)
        if not raw:  # Some VFR files have no frame after the last seek.
            times[i] = max(0.,t - .75)
            cmd[cmd.index("-ss")+1] = str(times[i])
            raw = sp.check_output(cmd)
        if not raw:
            raise ValueError(f"无法提取 {t:.2f} 秒处画面")
        x,y = (i%cols)*(w+6)+3, (i//cols)*(h+34)
        page[y:y+h, x:x+w] = np.frombuffer(raw, np.uint8).reshape(h,w,3)
        mins, cs = divmod(round(times[i]*100), 6000)
        for j,c in enumerate(f"{mins:02}:{cs//100:02}.{cs%100:02}"):
            for r,m in enumerate(DIGITS[c]):
                for k in range(3):
                    if int(m) & (4>>k):
                        a,b = x+9+j*13+k*3, y+h+8+r*3
                        page[b:b+3, a:a+3] = [177,228,239]
    shape = f"{page.shape[1]}x{page.shape[0]}"
    jpg = sp.check_output(FF + ["-f","rawvideo","-s",shape,"-pix_fmt","rgb24","-i","pipe:0",
                           "-frames:v","1","-q:v","3","-c:v","mjpeg","-f","image2pipe","-"], input=page.tobytes())
    dest.write_bytes(jpg)
    return np.round(times, 3).tolist()


def inspect(path, out, bpm):
    probe = json.loads(sp.check_output(["ffprobe","-v","error","-protocol_whitelist","file,pipe",
                         "-of","json","-show_streams","-show_format",str(path)]))
    streams = probe["streams"]
    v = next((s for s in streams if s["codec_type"]=="video" and not s.get("disposition",{}).get("attached_pic")), None)
    a = next((s for s in streams if s["codec_type"]=="audio"), None)
    if not v:
        raise ValueError("需要包含视频流的本地文件")
    duration = float(v.get("duration") or probe["format"].get("duration", 0))
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("无法确定视频时长")
    fps = float(Fraction(v["avg_frame_rate"] if v["avg_frame_rate"]!="0/0" else v["r_frame_rate"])) or 30.
    rotation = next((int(s["rotation"]) for s in v.get("side_data_list",[]) if "rotation" in s), 0)
    w,h = (v["height"],v["width"]) if rotation%180 else (v["width"],v["height"])
    start = float(a.get("start_time",0)) - float(v.get("start_time",0)) if a else 0.
    span = min(duration, LIMIT)
    media = dict(width=w,height=h,fps=round(fps,4),duration_s=duration,analyzed_s=span,
                 codec=v.get("codec_name"),audio_codec=a.get("codec_name") if a else None,
                 audio_start_s=round(start,4) if a else None)
    visual = scan_video(path, v, span, w/h, fps)
    audio, env = scan_audio(path, a, span)
    grid = reference_grid(path,a,span,start,visual["change_candidates_s"]) if bpm is None else None
    if grid is None:grid = rhythm(env,bpm,span,start,visual["change_candidates_s"])
    warnings = []
    if duration > span:
        warnings.append("仅检查前 30 分钟")
    if visual["near_black_s"]:
        warnings.append("检查近黑画面是否为计划内转场")
    if visual["low_motion_s"]:
        warnings.append("检查低运动区间是否为有意停留")
    if not a:
        warnings.append("没有音频轨道")
    elif audio["silent"]:
        warnings.append("音轨无声或电平很低")
    elif audio["hot_fraction"]>.0001 or audio["peak_dbfs"]>.2:
        warnings.append("解码采样峰值较高，有削顶风险，请回听")
    if audio.get("near_silence_s"):
        warnings.append("存在长静音，检查是否为留白")
    out.mkdir(parents=True,exist_ok=True)
    for name in ("analysis.json","sheet.jpg"):
        if (out/name).is_symlink() or (out/name).exists():
            raise ValueError("输出位置冲突")
    sheet = contact(path,v,span,w/h,fps,out/"sheet.jpg")
    result = dict(media=media,visual=visual,audio=audio,rhythm=grid,warnings=warnings,sheet_times_s=sheet,
                  notes="帧差包含闪烁和转场，不等于镜头数。reference_map 表示压缩音频匹配随包原曲并使用其拍点表。其他来源基于固定速度估算，可能有倍速和相位误差。区间单位为秒，静音时间以音轨起点计。预警需人工回看。")
    (out/"analysis.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(dict(media=media,changes=visual["change_count"],bpm=grid["bpm"],confidence=grid["confidence"],
                          warnings=warnings,out=str(out)),ensure_ascii=False))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("file",type=Path)
    cli.add_argument("--out",type=Path,required=True)
    cli.add_argument("--bpm",type=float,help="固定节拍速度，仍从音频估算相位")
    args = cli.parse_args()
    if not args.file.is_file() or not args.out.is_absolute():
        cli.error("需本地文件和绝对输出目录")
    if args.bpm is not None and not 30 <= args.bpm <= 300:
        cli.error("BPM 需在 30–300 之间")
    try:
        inspect(args.file.resolve(),args.out,args.bpm)
    except (OSError,ValueError,sp.SubprocessError) as error:
        cli.error(str(error))
