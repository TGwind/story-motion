"""Compare frames around rendered story-motion events, or shot starts without events."""
import argparse
import json
import math
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OFFSETS = (-4, 0, 3, 8)
ACCENT = "#7de8cb"


def select_rows(timeline, limit=7):
    count, fps = timeline["frames"], timeline["fps"]
    if type(count) is not int or count < 1 or not math.isfinite(fps) or fps <= 0:
        raise ValueError("timeline.json 的 frames 或 fps 无效")
    shots = timeline["shots"]
    events = timeline.get("events") or [dict(frame=s["first"], id="SHOT START") for s in shots]
    by_frame = {}
    for event in events:
        n, weight = event["frame"], event.get("weight", 1)
        if type(n) is not int or not 0 <= n < count or not math.isfinite(weight):
            raise ValueError("事件帧号或权重无效")
        if n not in by_frame or weight > by_frame[n]["weight"]:
            by_frame[n] = dict(event, weight=weight)
    if not by_frame:
        raise ValueError("时间线缺少事件和镜头")
    for n, event in by_frame.items():
        shot = next((s for s in shots if s["first"] <= n <= s["last"]), None)
        if shot is None:
            raise ValueError(f"帧 {n} 未落在任何镜头")
        event["shot"] = shot["index"] + 1

    # Preserve endpoints and strongest impact. Prefer unseen shots, then fill gaps.
    chosen = {min(by_frame), max(by_frame), max(by_frame, key=lambda n: by_frame[n]["weight"])}
    while len(chosen) < min(limit, len(by_frame)):
        covered = {by_frame[n]["shot"] for n in chosen}

        def priority(n):
            event = by_frame[n]
            distance = min(abs(n - c) for c in chosen)
            if event["shot"] not in covered:
                return 1, event["weight"], distance, -n
            return 0, distance, event["weight"], -n

        chosen.add(max(by_frame.keys() - chosen, key=priority))
    rows = []
    for n in sorted(chosen):
        samples = [max(0, min(count - 1, n + d)) for d in OFFSETS]
        rows.append(dict(by_frame[n], samples=samples))
    return rows


def extract(film, rows, count):
    # Also read through the last frame to reject a mismatched length in either direction.
    numbers = sorted({n for row in rows for n in row["samples"]} | {count - 1})
    expr = "+".join([f"eq(n,{n})" for n in numbers[:-1]] + [f"gte(n,{count - 1})"])
    vf = f"select='{expr}',scale=408:408:force_original_aspect_ratio=decrease:flags=lanczos"
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-n",
                        "-protocol_whitelist", "file,pipe", "-i", str(film), "-map", "0:V:0",
                        "-vf", vf, "-vsync", "0", "-frames:v", str(len(numbers) + 1),
                        "-pix_fmt", "rgb24", str(Path(tmp) / "%03d.ppm")], check=True)
        files = sorted(Path(tmp).glob("*.ppm"))
        if len(files) != len(numbers):
            raise ValueError("成片帧数与时间线不一致")
        tiles = {}
        for n, path in zip(numbers, files):
            with Image.open(path) as tile:
                tiles[n] = tile.copy()
        return tiles


def compose(rows, tiles, fps):
    w, h = next(iter(tiles.values())).size
    gap, stride = 12, h + 68
    sheet = Image.new("RGB", (4 * (w + gap) + gap, stride * len(rows) + gap), "#101923")
    draw = ImageDraw.Draw(sheet)
    try:
        song="/System/Library/Fonts/Supplemental/Songti.ttc"
        font = ImageFont.truetype(song,18) if Path(song).exists() else ImageFont.load_default(size=16)
    except TypeError:  # Pillow < 10.1
        font = ImageFont.load_default()
    for i, row in enumerate(rows):
        top = i * stride + 36
        tag = "  /  ".join(str(row[k])[:36] for k in ("id", "material") if row.get(k))
        tag = " ".join((tag if Path(song).exists() else tag.encode("ascii", "replace").decode()).split())
        draw.text((gap, top - 26), f"S{row['shot']:02}    {tag}", font=font, fill="#f0f6fa")
        for col, n in enumerate(row["samples"]):
            x = gap + col * (w + gap)
            delta = n - row["frame"]
            label = "HIT" if col == 1 else f"{delta:+d}f" if delta else "EDGE"
            if col == 1:
                draw.rectangle((x - 2, top - 2, x + w + 1, top + h + 1), fill=ACCENT)
            sheet.paste(tiles[n], (x, top))
            text = f"{label}    F{n}    {n / fps:.3f}s"
            draw.text((x, top + h + 7), text, font=font, fill=ACCENT if col == 1 else "#bdcddc")
    return sheet


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("film", type=Path)
    cli.add_argument("--timeline", type=Path, required=True)
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--limit", type=int, default=7, help="最多展示 3–24 个不同帧的事件")
    a = cli.parse_args()
    if not 3 <= a.limit <= 24:cli.error("limit 请用 3–24")
    if not all(p.is_absolute() for p in (a.film, a.timeline, a.out)):
        cli.error("请使用绝对路径")
    if not a.film.is_file() or not a.timeline.is_file():
        cli.error("需要本地成片和渲染后的 timeline.json")
    if a.out.suffix.lower() not in (".jpg", ".jpeg") or a.out.exists() or a.out.is_symlink():
        cli.error("请指定新的 JPG 文件，已有文件不会覆盖")
    try:
        timeline = json.loads(a.timeline.read_text(encoding="utf-8"))
        rows = select_rows(timeline, a.limit)
        sheet = compose(rows, extract(a.film, rows, timeline["frames"]), timeline["fps"])
        a.out.parent.mkdir(parents=True, exist_ok=True)
        with a.out.open("xb") as dest:
            sheet.save(dest, "JPEG", quality=94, subsampling=0)
        print(json.dumps(dict(out=str(a.out), samples=[r["samples"] for r in rows]), ensure_ascii=False))
    except (OSError, ValueError, TypeError, KeyError, OverflowError, subprocess.SubprocessError) as error:
        cli.error(str(error))


if __name__ == "__main__":
    main()
