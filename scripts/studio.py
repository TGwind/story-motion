#!/usr/bin/env python3
"""Local, frame-locked Canvas video production. Never load unreviewed scene code."""
import argparse, base64, copy, json, math, mimetypes, os, shutil, subprocess, sys, tempfile
from pathlib import Path
from contextlib import contextmanager
sys.dont_write_bytecode = True
import beats, duration
ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
SIZES = {"4:3":(1440,1080),"16:9":(1920,1080), "9:16":(1080,1920), "1:1":(1080,1080), "4:5":(1080,1350)}

def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")

def read(path):
    return json.loads(path.read_text(encoding="utf-8"))

def need(condition, reason):
    if not condition:
        raise ValueError(reason)

def setup(args):
    project = args.project
    if args.example in ("relief","earth"):need(args.ratio in (None,"4:3"),"立体样例按 4:3 调度镜头，其他构图先修改项目里的模型和机位")
    project.mkdir(parents=True, exist_ok=False)
    story = read(ASSETS / (args.example+".json"))
    if args.ratio: story['ratio'] = args.ratio
    write(project/"story.json", story)
    if args.example in ("relief","earth"):
        shutil.copytree(ASSETS/"storykit",project/"storykit",ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    if args.example=="earth":
        for fn in ("planet.py","earth.jpg","scene.js","sources.md"):
            shutil.copyfile(ASSETS/"planet"/fn,project/fn)
    elif args.example=="relief":
        shutil.copyfile(ASSETS/"relief.py",project/"model.py")
    else:
        shutil.copyfile(ASSETS / ("fable.js" if args.example=="actors" else "whale.js"), project/"scene.js")
    print(project/'story.json')

def compile_timeline(folder, variant, hook=False):
    p = copy.deepcopy(read(folder/"story.json"))
    shots = p["shots"]
    need(isinstance(shots,list) and shots,"镜头不能为空")
    need(p["ratio"] in SIZES, "比例可用 4:3、16:9、9:16、1:1、4:5")
    warnings=[]
    points=beats.plan(p,warnings)
    fps, bpm = p.setdefault("fps",60), p.setdefault("bpm",100)
    need(type(fps)==int and 12<=fps<=60 and 30<=bpm<=240,"fps 应为 12–60，bpm 应为 30–240")
    if variant == "B":
        alt = p.get("hookB")
        need(isinstance(alt,dict) and alt and set(alt)<=set("caption focus heading kicker visual".split()),
             "hookB 仅替换首镜的 caption / focus / heading / kicker / visual")
        shots[0].update(alt)
    if hook: p["shots"] = shots = shots[:1]
    elapsed, cursor = 0., 0
    for n,s in enumerate(shots,1):
        need(("beats" in s) != ("seconds" in s), f"第 {n} 镜应使用 beats 或 seconds 其中之一")
        duration = s["seconds"] if "seconds" in s else s["beats"]*60/bpm
        need(math.isfinite(duration) and duration>0, f"第 {n} 镜时长无效")
        elapsed += duration
        end = round(elapsed*fps)
        # Do not retime footage or a recorded voice, and keep all absolute-second cues.
        if ("beats" in s and n<len(shots) and not p["audio"].get("voice")
                and not any(x.get("visual")=="media" or "seconds" in x for x in shots)
                and duration>=.45 and shots[n].get("beats",0)*60/bpm>=.45):
            snapped=beats.align(elapsed,points,fps)
            if snapped>cursor:end=snapped
        need(end>cursor, f"第 {n} 镜短于一帧")
        s.update(start=cursor/fps, end=end/fps, first=cursor, last=end-1, index=n-1)
        cursor=end
        cap=s.get("caption","")
        need(isinstance(cap,str) and isinstance(s.get("visual"),str),f"第 {n} 镜需填写 visual，字幕为字符串")
        need(not s.get("focus") or s["focus"] in cap, f"第 {n} 镜 focus 不在字幕中")
        if len(cap.replace("\n",""))/(s["end"]-s["start"])>8:
            warnings.append(f"第 {n} 镜每秒超过 8 字符，复查阅读速度")
        if s["visual"]=="bars":
            need(1<=len(s["values"])<=5 and all(len(a)==2 and math.isfinite(a[1]) and a[1]>=0 for a in s["values"]),
                 f"第 {n} 镜 bars 只接受 1–5 条 [名称,非负数值]")
            if "scaleMax" in s:
                need(math.isfinite(s["scaleMax"]) and s["scaleMax"]>0 and s["scaleMax"]>=max(pair[1] for pair in s["values"]),f"第 {n} 镜 scaleMax 必须是正数且覆盖最大值")
        if s["visual"]=="route":
            need(len(s["points"])>=2 and all(len(a)>=2 and 0<=a[0]<=1 and 0<=a[1]<=1 for a in s["points"]), "points 使用 [x,y,标签]，坐标为 0–1")
        if s["visual"]=="sequence":
            subdir=s.get("folder","plates")
            need(isinstance(subdir,str) and folder in (folder/subdir).resolve().parents,"帧序列应使用项目内的子目录")
            need(type(s.get("plateOffset",0))==int and cursor+int(s.get("plateOffset",0))>=1 and s["first"]+s.get("plateOffset",0)>=0,"plateOffset 必须是整数，首图编号至少为 1")
        if s["visual"]=="media":
            need(s.get("file") and (folder/s["file"]).is_file(),f"第 {n} 镜找不到本地媒体文件")
            need(s.get("in",0)>=0, "in 不能为负")
    p.update(frames=cursor,duration=cursor/fps,variant=variant)
    beats.finish(p,points)
    # Event zero is the first musical onset, indices can include fractional beats.
    seen=set()
    resolved=[]
    for item in p.get("events",[]):
        ident=item["id"]
        need(isinstance(ident,str) and ident and ident not in seen,"每个物件事件需要唯一 id")
        seen.add(ident)
        need(("frame" in item) != ("beat" in item),f"{ident} 只填 frame 或 beat")
        if "beat" in item:
            b=item.pop("beat")
            need(points and isinstance(b,(float,int)) and math.isfinite(b) and b>=0,f"{ident} 缺少可用的拍点")
            left,right=math.floor(b),math.ceil(b)
            if hook and right>=len(points):continue
            need(right<len(points),f"{ident} 的拍点超出原曲")
            item["frame"]=round((points[left][0]+(b-left)*(points[right][0]-points[left][0]))*fps)
            item["cue"]=b
        at=item["frame"]
        if hook and at>=cursor:continue
        need(type(at)==int and 0<=at<cursor,f"{ident} 帧号超出片长")
        need(item.get("material") in ("wood","brass","paper","glass"),f"{ident} 的材质不支持")
        need(0<=item.get("weight",.5)<=1 and -1<=item.get("pan",0)<=1,f"{ident} 力度或声像超出范围")
        g=item.get("gain",1)
        need(type(g) in (float,int) and math.isfinite(g) and g>=0,f"{ident} 的 gain 必须是非负数")
        if g>2:warnings.append(f"{ident} 的拟音增益上限为 2")
        resolved.append(item)
    if "events" in p:p["events"]=sorted(resolved,key=lambda v:v["frame"])
    return p,warnings

def stamp(t):
    ms=round(t*1000)
    return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}"

def srt(p):
    return "\n".join(f"{i}\n{stamp(s['start'])} --> {stamp(s['end'])}\n{s['caption']}\n"
                     for i,s in enumerate((x for x in p["shots"] if x.get("caption")),1))

def local_media(page,p,folder):
    """Bind only the explicit local files into the offline origin."""
    paths = {}
    for key,spec in p.get("frameSets",{}).items():
        base=(folder/spec.get("folder","art")).resolve()
        need(folder in base.parents and key.isascii() and key.isalnum(),"frameSets 仅允许项目内子目录与英文数字名称")
        suffix=spec.get("extension","jpg")
        total=spec["count"]
        need(suffix in ("jpg","png") and type(total)==int and 1<=total<=18000,"序列格式或数量错误")
        spec["url"]="https://studio.invalid/frame/"+key+"/"
        for i in range(1,total+1):
            name=spec.get("prefix",key)+str(i).zfill(spec.get("digits",6))+"."+suffix
            path=(base/name).resolve()
            need(path.parent==base and path.is_file() and path.stat().st_size>0,f"缺少项目帧 {path}")
            paths[spec["url"]+str(i)]=(path,"image/jpeg" if suffix=="jpg" else "image/png")
    for s in p["shots"]:
        if s["visual"]=="sequence":
            base=(folder/s.get("folder","plates")).resolve()
            s["src"]="https://studio.invalid/plates/%d/"%s["index"]
            for n in range(s["first"],s["last"]+1):
                num=1+n+s.get("plateOffset",0)
                path=(base/f"{num:06}.png").resolve()
                need(path.parent==base and path.is_file() and path.stat().st_size>0,f"镜头 {s['index']+1} 缺少有效帧 {path}")
                paths[s["src"]+str(n)]=(path,"image/png")
            continue
        if s["visual"]!="media": continue
        path=(folder/s["file"]).resolve()
        kind=mimetypes.guess_type(str(path))[0] or ""
        need(kind.startswith(("image/","video/")) and kind!="image/svg+xml","请使用本地栅格图或 Chrome 可解码的视频")
        url="https://studio.invalid/m/"+str(s["index"])
        paths[url]=(path,kind)
        s["src"]=url
        s["isVideo"]=kind.startswith("video/")
    def handle(route):
        url=route.request.url
        if url=="https://studio.invalid/":
            return route.fulfill(content_type="text/html",body='<!doctype html><meta charset=utf-8><canvas id="film"></canvas>')
        if url not in paths: return route.abort()
        path,mime=paths[url]
        size=path.stat().st_size
        value=route.request.headers.get("range","")
        if value.startswith("bytes="):
            start,end=value[6:].split("-",1)
            start=int(start or 0)
            if start>=size: return route.fulfill(status=416)
            end=min(size-1,int(end or size-1),start+4194303)
            with path.open("rb") as f:
                f.seek(start)
                data=f.read(end-start+1)
            return route.fulfill(status=206,headers={"Accept-Ranges":"bytes","Content-Range":f"bytes {start}-{end}/{size}"},content_type=mime,body=data)
        return route.fulfill(content_type=mime,path=path,headers={"Accept-Ranges":"bytes"})
    page.route("**/*",handle)
    page.goto("https://studio.invalid/")

@contextmanager
def canvas(p,folder,scale):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        chrome = os.getenv("STORY_CHROME")
        if chrome: opts={"executable_path":chrome}
        elif Path("/Applications/Google Chrome.app").exists(): opts={"channel":"chrome"}
        else: opts={}
        browser=pw.chromium.launch(headless=True,chromium_sandbox=True,args=['--disable-background-networking'],**opts)
        try:
            page=browser.new_page(service_workers="block",accept_downloads=False)
            local_media(page,p,folder)
            for file in [ASSETS/"actors.js", ASSETS/"pulse.js", ASSETS/"atelier.js", ASSETS/"explain.js", ASSETS/"stage.js", folder/"scene.js"]:
                if file.exists(): page.evaluate("(code) => { (0,eval)(code); }", file.read_text(encoding="utf-8"))
            page.evaluate("async a=>await boot(...a)",[p,*SIZES[p["ratio"]],scale])
            yield page
        finally: browser.close()

def frame(page,n,quality=.955):
    return base64.b64decode(page.evaluate("a=>paint(...a)",[n,quality]))

def board(page,p,out):
    from PIL import Image,ImageDraw
    from io import BytesIO
    shots=p["shots"]
    w,h=SIZES[p["ratio"]]
    tw=320 if w>=h else 225
    th=round(tw*h/w)
    cols=min(4,len(shots)) if len(shots)>8 else min(len(shots),math.ceil(len(shots)/2)) if len(shots)>4 else len(shots)
    for k in range(0,len(shots),24):
        group=shots[k:k+24]
        sheet=Image.new("RGB",(cols*tw,math.ceil(len(group)/cols)*(th+24)),"#111824")
        draw=ImageDraw.Draw(sheet)
        for i,s in enumerate(group):
            n=round(s["first"]+.55*(s["last"]-s["first"]))
            tile=Image.open(BytesIO(frame(page,n)))
            x,y=(i%cols)*tw,(i//cols)*(th+24)
            sheet.paste(tile.resize((tw,th),Image.Resampling.LANCZOS),(x,y))
            draw.text((x+6,y+th+5),f"{s['index']+1:02}   {s['start']:.2f} - {s['end']:.2f}s",fill="white")
        sheet.save(out/("board.jpg" if not k else f"board-{k//24+1}.jpg"),quality=94)
    cover=min(p["frames"]-1,max(0,round(p.get("coverTime",.45)*p["fps"])))
    (out/"cover.jpg").write_bytes(frame(page,cover,.99))

def encode(page,p,out,wav,draft):
    dest=out/"film.mp4"
    cmd=["ffmpeg","-nostdin","-v","error","-n","-f","image2pipe","-framerate",str(p["fps"]),"-vcodec","mjpeg","-i","pipe:0"]
    if wav:cmd+=["-i",str(wav),"-c:a","aac","-b:a","192k"]
    cmd+=["-c:v","libx264","-crf","20" if draft else "16","-preset","veryfast" if draft else "fast",
          "-pix_fmt","yuv420p","-movflags","+faststart",str(dest)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for n in range(p["frames"]):
            proc.stdin.write(frame(page,n,.91 if draft else .967))
            if n%max(1,p["fps"]*4)==0: print(f"{n}/{p['frames']}",flush=True)
        proc.stdin.close()
        need(proc.wait()==0,"FFmpeg 编码失败")
    finally:
        if proc.poll() is None: proc.terminate(); proc.wait()
    info=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_entries",
          "stream=codec_type,nb_frames,width,height,duration,codec_name","-of","json",str(dest)]))["streams"]
    video=next(i for i in info if i["codec_type"]=="video")
    need(int(video["nb_frames"])==p["frames"],"实际帧数与分镜不符")
    if wav: need(any(i["codec_type"]=="audio" and abs(float(i["duration"])-p["duration"])<.1 for i in info),"音频时长异常")
    return info

def verify_sequence(folder,p,hook):
    if not any(s["visual"]=="sequence" for s in p["shots"]):return
    meta=folder/"plates/render.json"
    plan=folder/"plan.json"
    if meta.is_file():
        import hashlib
        manifest=read(meta)
        for name,key in [("model.py","model"),("plan.json","plan")]:
            need(hashlib.sha256((folder/name).read_bytes()).hexdigest()==manifest[key],f"{name} 与帧序列不一致，需要重新渲染")
    if not plan.exists():return
    previous=read(plan)
    def timing(data):
        end=p["frames"] if hook else data["frames"]
        shots=data["shots"][:1] if hook else data["shots"]
        return (data["ratio"],data["fps"],end,[(s["first"],s["last"]) for s in shots],
                [(e["id"],e["frame"],e.get("weight",.5)) for e in data.get("events",[]) if e["frame"]<end])
    need(timing(previous)==timing(p),"分镜或落点已变动，需重新输出 plan.json 和帧序列，请换新项目目录")

def contact_table(p,dest):
    """UTF-8 TSV for artists. Project frames are zero based, Blender starts at one."""
    import csv
    if not p.get("events"):return
    with dest.open("x",encoding="utf-8-sig",newline="") as f:
        out=csv.writer(f,delimiter="\t",lineterminator="\n")
        out.writerow(["物件","镜头","拍点序号","秒","项目帧","Blender帧","48kHz采样点","音色","力度","声像","增益"])
        for e in p["events"]:
            n=e["frame"]
            shot=next(s["index"]+1 for s in p["shots"] if s["first"]<=n<=s["last"])
            name=e["id"]
            if name.lstrip().startswith(("=","+","-","@")):name="'"+name
            out.writerow([name,shot,e.get("cue",""),f"{n/p['fps']:.4f}",n,n+1,round(n*48000/p["fps"]),
                          e["material"],e.get("weight",.5),e.get("pan",0),e.get("gain",1)])

def run(a):
    p,warnings=compile_timeline(a.project,a.variant,a.hook)
    if a.command=="render" and not a.boards:
        duration.validate_frames(p['frames'],p['fps'])
    elif a.command=="check" and not a.study:
        duration.validate_frames(p['frames'],p['fps'])
    if a.hook and p.get("audio",{}).get("voice") and not a.silent and not a.boards:
        raise ValueError("开场试片需提供单独短旁白，或使用 --silent；全长旁白请渲染整片")
    if a.command=="plan":
        need(not a.hook,"plan 需使用完整时间线")
        target=a.project/"plan.json"
        with target.open("x",encoding="utf8") as handle:json.dump(p,handle,ensure_ascii=False,indent=2)
        print(target)
        return
    if a.command=="check":
        print(json.dumps({"frames":p["frames"],"seconds":p["duration"],"warnings":warnings,"beatCount":len(p.get("cues",[])), "events":len(p.get("events",[])), "audio":p.get("audio",{}).get("music")},ensure_ascii=False));return
    verify_sequence(a.project,p,a.hook)
    mode="boards" if a.boards else "draft" if a.draft else "master"
    out=a.out or (a.project/"renders"/(mode+"-"+a.variant+("-hook" if a.hook else "")))
    out.mkdir(parents=True,exist_ok=True)
    need(not any(out.iterdir()),"输出目录需为空，请通过 --out 指定一个新的版本目录")
    report={"mode":mode,"warnings":warnings,"variant":a.variant,"hook":a.hook,"frames":p["frames"],"seconds":p["duration"]}
    if p.get("events"):
        report["contacts"]=[dict(id=e["id"],frame=e["frame"],sample=round(48000*e["frame"]/p["fps"]),material=e["material"]) for e in p["events"]]
    if "cues" in p:
        cues=p["cues"]
        report["beatSync"]={"points":len(cues),"accents":sum(r["accent"] for r in cues),
              "offset":p["audio"]["offset"],"loop":p["beatLoop"],"music":p["audio"]["music"],"bpm":p["bpm"],"sha256":p["musicHash"],
              "maxQuantizationMs":round(1000*max((abs(i["frame"]/p["fps"]-i["time"]) for i in cues),default=0),2),
              "cutsToNearestBeatFrames":[min((abs(s["first"]-i["frame"]) for i in cues),default=None) for s in p["shots"][1:]]}
    scale=(544/1080 if p['ratio']=='4:5' else .5) if a.draft or a.boards else 1
    with tempfile.TemporaryDirectory() as td,canvas(p,a.project,scale) as page:
        board(page,p,out)
        (out/"captions.srt").write_text(srt(p),encoding="utf-8")
        write(out/"timeline.json",p)
        contact_table(p,out/"contacts.tsv")
        report["layout"]=page.evaluate("()=>window.layout")
        for item in report["layout"]:
            if item["small"]: warnings.append(f"第 {item['shot']} 镜有小字，检查手机可读性")
        if not a.boards:
            wav=None
            if not a.silent:
                from score import make_audio
                wav=Path(td)/"mix.wav"
                report["audio"]=make_audio(p,a.project,wav)
                warnings.extend(report["audio"]["warnings"])
            report["streams"]=encode(page,p,out,wav,a.draft)
            report["durationCheck"]=duration.validate_export(out/"film.mp4")
    write(out/"report.json",report)
    print(str(out),*warnings,sep="\n")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="command",required=True)
    for action in ("init","check","plan","render"):
        ap=sub.add_parser(action)
        ap.add_argument("project",type=lambda x:Path(x).expanduser().resolve())
        if action=="init":
            ap.add_argument("--example",choices=["actors","whale","relief","earth"],default="actors")
            ap.add_argument("--ratio",choices=SIZES)
        else:
            ap.add_argument("--variant",choices=["A","B"],default="A")
            ap.add_argument("--hook",action="store_true",help="仅检查首镜的静态分镜或数据")
            if action=="check":ap.add_argument("--study",action="store_true",help="仅校验短镜头的分镜数据，不允许导出短片")
            if action=="render":
                ap.add_argument("--out",type=lambda x:Path(x).expanduser().resolve())
                ap.add_argument("--draft",action="store_true")
                ap.add_argument("--boards",action="store_true")
                ap.add_argument("--silent",action="store_true")
    args=parser.parse_args()
    if args.command=="init": setup(args)
    else: run(args)

if __name__=="__main__":
    try: main()
    except (ValueError,KeyError,TypeError,FileNotFoundError,FileExistsError) as ex:
        sys.exit(f"检查项目参数、路径和本地依赖：{ex}")
