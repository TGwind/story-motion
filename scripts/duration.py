"""Check the 2–5 minute delivery window before rendering and on the exported film."""
import argparse
import json
import subprocess
from fractions import Fraction
from pathlib import Path

MIN_S, MAX_S = 120, 300
MS = Fraction(1, 1000)  # MP4 movie timescale rounding


def validate_frames(frames, fps):
    """Return seconds for a valid frame count. Never round across a boundary."""
    if type(frames) is not int or frames <= 0 or type(fps) not in (int, float, Fraction):
        raise ValueError("帧数须为正整数，帧率须为正数")
    try:
        rate = Fraction(str(fps))
    except (ValueError, ZeroDivisionError):
        raise ValueError("帧率须为有限正数") from None
    if rate <= 0:
        raise ValueError("帧率须为有限正数")
    seconds = frames / rate
    if not MIN_S <= seconds <= MAX_S:
        raise ValueError(f"成片须为 2–5 分钟（含两端），当前 {frames} 帧，{float(seconds):.6f} 秒")
    return float(seconds)


def _probe(path):
    fields = ("stream=codec_type,codec_name,nb_read_frames,nb_frames,avg_frame_rate,"
              "duration_ts,time_base,start_pts,sample_rate:stream_disposition=attached_pic:"
              "format=duration,start_time")
    result = subprocess.run(["ffprobe", "-v", "error", "-protocol_whitelist", "file,pipe",
                             "-count_frames", "-show_entries", fields, "-of", "json", str(path)],
                            capture_output=True, text=True)
    if result.returncode or result.stderr.strip():
        raise ValueError("成片读取或解码失败 " + result.stderr.strip()[:250])
    data = json.loads(result.stdout)
    video = next((s for s in data["streams"] if s["codec_type"] == "video"
                  and not s.get("disposition", {}).get("attached_pic")), None)
    if not video:
        raise ValueError("成片缺少视频流")
    audio = next((s for s in data["streams"] if s["codec_type"] == "audio"), None)
    return video, audio, data["format"]


def _timing(stream):
    tick = Fraction(stream["time_base"])
    start, duration = int(stream["start_pts"]) * tick, int(stream["duration_ts"]) * tick
    if duration <= 0 or int(stream["nb_read_frames"]) <= 0:
        raise ValueError("媒体流没有有效帧或时长")
    return start, duration


def validate_export(mp4):
    """Count decoded frames and check stream timestamps. A silent render is valid."""
    path = Path(mp4).resolve()
    if not path.is_file():
        raise ValueError("未找到本地成片")
    try:
        video, audio, container = _probe(path)
        frames, fps = int(video["nb_read_frames"]), Fraction(video["avg_frame_rate"])
        declared = int(video.get("nb_frames", frames))
        start, duration = _timing(video)
        length, origin = Fraction(container["duration"]), Fraction(container["start_time"])
        if audio:
            astart, aduration = _timing(audio)
            padding = Fraction(1024, int(audio["sample_rate"])) if audio["codec_name"] == "aac" else 0
    except (KeyError, TypeError, ZeroDivisionError) as err:
        raise ValueError(f"无法核验成片的帧数、帧率或时间戳（{err}）") from None

    validate_frames(frames, fps)
    if frames != declared or abs(frames / fps - duration) > MS:
        raise ValueError("解码帧数、平均帧率与视频流时长不一致")
    if not MIN_S <= duration <= MAX_S:
        raise ValueError(f"视频流时长 {float(duration):.6f} 秒超出 120–300 秒")
    if abs(origin) > MS or abs(start) > MS:
        raise ValueError("成片容器或视频流未从零开始")

    report = dict(frames=frames, fps=float(fps), videoSeconds=float(duration),
                  containerSeconds=float(length), audioSeconds=None)
    end = start + duration
    if audio:
        # Allow one AAC access unit of trailing padding, never an extra video frame.
        delta = astart + aduration - end
        if abs(astart - start) > MS or abs(delta) > padding + MS:
            raise ValueError(f"音画不同步，起点相差 {float(astart-start)*1000:.2f} ms，"
                             f"终点相差 {float(delta)*1000:.2f} ms")
        report.update(audioSeconds=float(aduration), avEndDeltaMs=round(float(delta)*1000, 3))
        end = max(end, astart + aduration)
    if abs(origin + length - end) > MS or length < MIN_S or (length > MAX_S and end <= MAX_S):
        raise ValueError(f"容器时长 {float(length):.6f} 秒与成片范围或音视频终点不符")
    return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("film", type=Path)
    args = cli.parse_args()
    if not args.film.is_absolute():
        cli.error("请使用成片绝对路径")
    try:
        print(json.dumps(validate_export(args.film), ensure_ascii=False))
    except (ValueError, OSError) as error:
        cli.error(str(error))
