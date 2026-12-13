"""Timing, accents and musical loop for the supplied edit. No song lookup at render time."""
from pathlib import Path
import hashlib, json, subprocess
import numpy as np

ROOT=Path(__file__).resolve().parent.parent / 'assets'
TRACK=ROOT/"beat.m4a"
MAP=ROOT/"beat.json"
START=13
STOP=241
PERIOD=2/3
INTRO=[0,.627,1.293,1.963,2.63,3.305,3.97,4.638,5.333,5.86,6.347,6.763,7.240,8.010]

def digest():
    return hashlib.sha256(TRACK.read_bytes()).hexdigest()

def measure():
    """Make an onset map once. The intro and first drop are hand timed."""
    from scipy import signal
    raw=subprocess.check_output(["ffmpeg","-nostdin","-v","error","-i",str(TRACK),"-ac","1","-ar","12000","-f","f32le","-"])
    x=np.frombuffer(raw,dtype='<f4')
    y=signal.sosfilt(signal.butter(3,[42,140],btype='bandpass',fs=12000,output='sos'),x)
    env=np.sqrt(np.mean(y[:len(y)//60*60].reshape(-1,60)**2,axis=1))
    smooth=np.convolve(env,np.ones(3)/3,'same')
    punch=smooth-np.roll(smooth,5)
    frames=[]
    for k in range(13,246):
        center=round(k*PERIOD*200)
        region=punch[center-12:center+25]
        amt=float(region.max())
        phase=(int(np.argmax(region))-12)*.005-.02
        frames.append((k,amt,phase))
    rows=[[x, power, strong] for x,power,strong in zip(INTRO,
             [.91,.67,.8,.67,.84,.55,.73,.53,.5,.8,.87,.88,1,.65],
             [1,0,0,0,1,0,0,0,0,0,0,0,1,0])]
    for idx,(k,amp,shift) in enumerate(frames):
        near=[s for _,v,s in frames[max(0,idx-4):idx+5] if v>.16 and -.02<s<.095]
        center=float(np.median(near)) if near else (.07 if k>201 else .014)
        offset=center+(.3*(shift-center) if amp>.17 and abs(shift-center)<.029 else 0)
        accent=(k-START)%4==0 and amp>.16
        power=max(.14,min(1.,amp/.42+.12*accent))
        rows.append([round(k*PERIOD+offset,4),round(power,3),int(accent)])
    return {"sha256":digest(),"bpm":90,"rows":rows,"loop":[rows[14][0],rows[14+STOP-START][0]]}

CALM=ROOT/"calm.m4a"
ASSETS={"reference":(TRACK,MAP),"calm":(CALM,ROOT/"calm.json")}
PROFILES={"科普冷知识":"calm","科普":"calm","冷知识":"calm","历史科普":"calm","知识科普":"calm","历史冷知识":"calm","原理讲解":"calm","explainer":"calm","science":"calm","trivia":"calm","人物传奇":"reference","历史传奇":"reference","legend":"reference","biography":"reference"}

def measure_calm():
    """The supplied edit repeats after exactly 116 s, slightly off-grid.
    Fit the pulse to recurring snare/transient intervals, measure each hit separately."""
    from scipy import signal
    raw=subprocess.check_output(["ffmpeg","-nostdin","-v","error","-i",str(CALM),"-ac","1","-ar","12000","-f","f32le","-"])
    x=np.frombuffer(raw,dtype="<f4")
    def layer(lo,hi):
        a=signal.sosfilt(signal.butter(3,[lo,hi],btype="bandpass",fs=12000,output="sos"),x)
        env=np.sqrt(np.mean(a[:len(a)//60*60].reshape(-1,60)**2,axis=1))
        y=np.convolve(env,np.ones(4)/4,"same")
        return np.maximum(0,y-np.roll(y,5))
    energy=.70*layer(40,130)+layer(160,1350)+.65*layer(3000,5400)
    period=.53143
    rows=[]
    for segment,limit in [(0,218),(116,220)]:
        for k in range(limit):
            t=segment+.102+k*period
            center=round(t*200)
            win=energy[center-3:center+12]
            hit=int(np.argmax(win))
            amp=min(1.,max(.08,float(win[hit])/.27))
            delta=(hit-5)*.005
            rows.append([round(t+(.42*delta if amp>.29 and abs(delta)<.020 and k>0 else 0),5),
                         round(amp,3),int(k%4==0 and amp>=.28)])
    return dict(sha256=hashlib.sha256(CALM.read_bytes()).hexdigest(),bpm=round(60/period,5),
                loop=[rows[16][0],rows[218+192][0]],rows=rows,usable=232.70,phaseReset=116.0)

def plan(p,notes):
    cfg=p.setdefault("audio",{})
    choice=cfg.get("music")
    if choice=="synth" and cfg.get("useSynth") is True:return None
    if choice in (None,"auto","synth"):
        genre=p.get("genre","")
        if genre and genre not in PROFILES:notes.append("未识别的 genre，沿用原燃曲。可明确填写 audio.music")
        choice=PROFILES.get(genre,"reference")
    if choice not in ASSETS:return None
    track,mapping=ASSETS[choice]
    raw=mapping.read_bytes()
    data=json.loads(raw)
    # Freeze the source at planning time so later sync checks use the same score.
    if track.exists():
        if data["sha256"]!=hashlib.sha256(track.read_bytes()).hexdigest():
            raise ValueError(f"{track.name} 与 {mapping.name} 校验不匹配")
        p["musicSource"]="recording"
        p["musicHash"]=data["sha256"]
    else:
        p["musicSource"]="procedural"
        p["musicHash"]=hashlib.sha256(raw).hexdigest()
    bpm=data['bpm']
    if p.get("bpm") not in (None,bpm): notes.append(f"按所选音乐调整为约 {bpm:g} BPM，请复查片长")
    p['bpm']=bpm
    cfg.update(music=choice)
    cfg.setdefault("fx",False)
    estimate=sum(s['seconds'] if 'seconds' in s else s['beats']*60/bpm for s in p["shots"])
    a,b=data["loop"]
    default=data['rows'][0][0] if choice=="calm" else (a if estimate<=24 else 0)
    origin=float(cfg.get("offset",default))
    if not 0<=origin<b:raise ValueError(f"参考音乐 offset 须在 0 至 {b} 秒之间（不含终点）")
    cfg["offset"]=origin
    repeat=origin+estimate>data.get("usable",164)
    p["beatLoop"]=[a,b] if repeat else None
    base=data["rows"]
    points=[]
    cycle=0
    while True:
        for position,power,accent in base:
            if repeat and (position>=b or (cycle and position<a)):continue
            at=position+cycle*(b-a)-origin
            if -.00001<=at<estimate+.45:points.append([round(max(at,0),5),power,accent])
        if not repeat or b+cycle*(b-a)-origin>estimate+.45:break
        cycle+=1
    if repeat:notes.append("片长超过所选节拍表，已按小节循环")
    return points

def finish(p,points):
    if points is None:return
    fps=p["fps"]
    times=[(round(t*fps),amp,accent,t) for t,amp,accent in points if round(t*fps)<p["frames"]]
    p["cues"]=[{"frame":n,"strength":amp,"accent":bool(accent),"time":t} for n,amp,accent,t in times]
    for shot in p["shots"]:
        shot["pulseFrames"]=[n for n,_,_,_ in times if shot["first"]<=n<=shot["last"]]

def align(nominal,points,fps):
    if points is None:return round(nominal*fps)
    time=min(points,key=lambda it:abs(it[0]-nominal))[0] if points else nominal
    return round((time if abs(time-nominal)<=.175 else nominal)*fps)

def mix_track(decode,project,rate,n):
    """Keep native timing and pitch. For repeats, crossfade before the next downbeat."""
    offset=round(project["audio"]["offset"]*rate)
    track,_=ASSETS[project["audio"]["music"]]
    if not track.is_file():
        raise ValueError("分镜依赖本地录音，请恢复原文件或重新编排时间线")
    if project.get("musicHash")!=hashlib.sha256(track.read_bytes()).hexdigest():
        raise ValueError("音轨和分镜版本不同，请重新编排时间线")
    source=decode(ROOT,track.name,234 if track==CALM else 166)
    loop=project["beatLoop"]
    if not loop:
        if len(source)-offset<n:raise ValueError("原声音频短于项目")
        return source[offset:offset+n].copy()
    start,stop=(round(t*rate) for t in loop)
    out=np.empty((n,2),np.float32)
    pos=0
    while pos<n:
        count=min(n-pos,stop-offset)
        if count<=0: raise ValueError("配乐循环区间无效")
        out[pos:pos+count]=source[offset:offset+count]
        pos+=count
        if pos<n:
            length=min(start,count,round((.095 if track==CALM else .034)*rate))
            ramp=np.linspace(0,1,length,dtype=np.float32)[:,None]
            out[pos-length:pos]*=1-ramp
            out[pos-length:pos]+=source[start-length:start]*ramp
            offset=start
    return out

if __name__=="__main__":
    import sys
    print(json.dumps(measure_calm() if '--calm' in sys.argv else measure(),ensure_ascii=False,indent=1))
