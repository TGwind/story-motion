"""Audit delivery MP4s at source cadence. Do not turn a low-motion hold into an encoding failure."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys

import numpy as np


def runs(indices, fps):
    groups = []
    for value in indices:
        if not groups or value > groups[-1][1]+1:
            groups.append([value, value])
        else:
            groups[-1][1] = value
    return [dict(fromFrame=a-1, throughFrame=b, seconds=round((b-a+1)/fps, 4))
            for a, b in groups]


def audit(file, wanted=None):
    if not file.is_absolute() or not file.is_file():
        raise ValueError("请输入成片的本地绝对路径")
    opts = ["-v","error","-protocol_whitelist","file,pipe"]
    # Reorder presentation timestamps, because H.264 B pictures arrive out of order.
    data = json.loads(subprocess.check_output(["ffprobe",*opts,"-select_streams","V:0",
        "-show_packets","-show_streams","-show_entries",
        "stream=time_base,width,height,avg_frame_rate:packet=pts","-of","json",str(file)]))
    if not data.get("streams") or not data.get("packets"):
        raise ValueError("缺少视频流或时间戳")
    stream = data["streams"][0]
    pts = sorted(int(a["pts"]) for a in data["packets"])
    tb = Fraction(stream["time_base"])
    fps = Fraction(str(wanted or stream["avg_frame_rate"]))
    if fps<=0 or tb<=0 or len(pts)<2:
        raise ValueError("帧率或时基无效")
    delta = np.diff(pts)
    ticks = float(1/(tb*fps))
    error = np.abs(np.asarray(pts)-pts[0]-np.arange(len(pts))*ticks)
    off = np.flatnonzero(error>0.5001).tolist()
    bad = (np.flatnonzero((delta<=0) | (np.abs(delta-ticks)>.99999))+1).tolist()
    width,height = stream["width"],stream["height"]
    k = min(1.,240/max(width,height))
    w,h = round(width*k),round(height*k)
    cmd = ["ffmpeg","-nostdin","-xerror",*opts,"-i",str(file),"-map","0:V:0",
           "-vf",f"scale={w}:{h}:flags=area,format=gray","-fps_mode","passthrough",
           "-f","rawvideo","-"]
    prev = None
    differences = []
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
        while True:
            block=proc.stdout.read(w*h)
            if not block:break
            if len(block)!=w*h:raise ValueError("不完整的视频帧")
            frame=np.frombuffer(block,np.uint8).astype(np.int16)
            if prev is not None:
                differences.append(float(np.abs(frame-prev).mean()))
            prev=frame
        if proc.wait()!=0:raise ValueError("视频解码失败")
    if len(pts)!=len(differences)+1:raise ValueError("帧数与 MP4 视频包数量不符，请检查时间轴")
    scores=np.array(differences)
    same=(np.flatnonzero(scores==0)+1).tolist()
    quiet=(np.flatnonzero(scores<.06)+1).tolist()
    pauses=[a for a in runs(quiet,float(fps)) if a["seconds"]>=.25]
    return dict(file=file.name,frames=len(pts),fps=float(fps),intervalMs=round(1000/float(fps),5),
                regularPts=not bad and not off,maxPtsErrorMs=round(float(error.max())*float(tb)*1000,6),
                offGridCount=len(off),offGridFirst=off[:25],badIntervals=bad[:25],
                lumaSize=[w,h],adjacentEqualCount=len(same),equalRanges=runs(same,float(fps))[:50],
                lowMotionRanges=pauses[:50],lowMotionCount=len(pauses),
                note="缩小后的亮度相同或连续低运动只提示复查。静止构图可能合理。时间戳整齐也不能保证所有设备播放流畅。")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("file",type=Path)
    cli.add_argument("--fps",help="预期的固定帧率，例如 60 或 30000/1001")
    a=cli.parse_args()
    try:
        result=audit(a.file,a.fps)
    except (ValueError,KeyError,ZeroDivisionError,OSError,subprocess.SubprocessError) as exc:
        cli.error(str(exc))
    print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
    sys.exit(0 if result["regularPts"] else 1)
