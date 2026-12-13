"""Map actual retention points to shot windows without inferring causality."""
import argparse, json
from pathlib import Path

def summarize(version, timeline):
    started=version["starts"]
    if type(started)!=int or started<=0:
        raise ValueError("starts 请输入有效起播整数")
    r={"starts":started}
    for key,field in (("at3","hold3_pct"),("completed","completion_pct"),("shares","shares_per_1000")):
        v=version.get(key)
        if v is None: continue
        if type(v)!=int or v<0 or (v>started and key!="shares"):
            raise ValueError(f"{key} 计数不合范围")
        r[field]=round(v/started*(1000 if key=="shares" else 100),3)
    points=version.get("retention",[])
    losses=[]
    for i,(sec,pct) in enumerate(points):
        if not (0<=sec<=timeline["duration"]+.05 and 0<=pct<=100):
            raise ValueError("留存点为 [秒,百分数]，请检查范围")
        if not i: continue
        start,before=points[i-1]
        if sec<=start: raise ValueError("留存点时间须递增")
        if pct>=before: continue
        hits=[{"shot":k,"text":s.get("caption") or s.get("heading","")}
              for k,s in enumerate(timeline["shots"],1) if s["start"]<sec and s["end"]>start]
        losses.append({"interval_s":[start,sec],"loss_pp":round(before-pct,3),
                       "pp_per_s":round((before-pct)/(sec-start),3),"review":hits})
    r["review_intervals"]=sorted(losses,key=lambda x:-x["loss_pp"])[:3]
    return r

def compare(project,raw):
    shots=project["shots"]
    if not shots or "start" not in shots[0] or "duration" not in project:
        raise ValueError("使用渲染后的 timeline.json")
    if not raw.get("scope"): raise ValueError("请记录平台、日期、来源、分母及观察窗口")
    variants=raw["variants"]
    if not set(variants) or not set(variants)<={"A","B"}:
        raise ValueError("variants 允许 A 或 B 或两者")
    out={"scope":raw["scope"], "variants":{}}
    for key,v in variants.items():
        first=v.get("first")
        if set(variants)=={"A","B"} and not first:
            raise ValueError("比较两版时请用 first 标注各自首镜内容")
        result=summarize(v,project)
        if first:
            result["first"]=first
            for block in result["review_intervals"]:
                for shot in block["review"]:
                    if shot["shot"]==1:shot["text"]=first
        out["variants"][key]=result
    if len(variants)==2:
        if raw.get("same_basis") is True:
            a,b=out["variants"]["A"],out["variants"]["B"]
            delta={}
            for field in ("hold3_pct","completion_pct","shares_per_1000"):
                if field in a and field in b:
                    delta[field.replace("_pct","_pp")]=round(b[field]-a[field],3)
            out["B_minus_A"]=delta
        else: out["comparison"]="口径尚未确认，分开报告"
    out["note"]="观察值，未检验因果或显著性。留存下降区间可能跨多个镜头，需回看前后文。"
    return out

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("timeline",type=Path)
    ap.add_argument("metrics",type=Path)
    args=ap.parse_args()
    try:
        data=compare(*[json.loads(p.read_text(encoding="utf-8")) for p in (args.timeline,args.metrics)])
        print(json.dumps(data,ensure_ascii=False,indent=2))
    except (ValueError,OSError,TypeError,KeyError) as e:
        ap.error(f"检查输入数据：{e}")
