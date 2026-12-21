"""Conservative silence-based trimming with explicit reviewed-plan rendering."""
import argparse
import json
import math
import re
import subprocess
from pathlib import Path

def probe(path):
    info=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_format","-show_streams","-of","json",str(path)]))
    duration=float(info["format"]["duration"])
    if not math.isfinite(duration) or duration<=0 or not any(s["codec_type"]=="audio" for s in info["streams"]) or not any(s["codec_type"]=="video" for s in info["streams"]):
        raise ValueError("Valid video and audio streams required")
    return duration

def detect(path, threshold=-40, minimum=.8):
    result=subprocess.run(["ffmpeg","-hide_banner","-nostdin","-i",str(path),"-map","0:a:0","-vn","-af",f"silencedetect=n={threshold}dB:d={minimum}","-f","null","-"],capture_output=True,text=True,check=True)
    return [(float(end)-float(length),float(end)) for end,length in re.findall(r"silence_end:\s*([\d.]+)\s*\|\s*silence_duration:\s*([\d.]+)",result.stderr)]

def plan(duration, silences, padding=.2, min_cut=.4, min_keep=.5):
    cuts=[]
    for start,end in sorted(silences):
        start=max(min_keep,start+padding)
        end=min(duration-min_keep,end-padding)
        if end-start<min_cut or (cuts and start-cuts[-1][1]<min_keep):
            continue
        cuts.append((start,end))
    keep=[]
    cursor=0.
    for start,end in cuts:
        keep.append([cursor,start])
        cursor=end
    keep.append([cursor,duration])
    return {"duration":duration,"remove":[list(c) for c in cuts],"keep":keep,"estimated_duration":sum(b-a for a,b in keep),"review_required":True,"limitations":"Silence is not speech recognition. Quiet words, intentional pauses and music may be misclassified."}

def render(source, output, keep, duration):
    if source.resolve()==output.resolve() or output.exists():
        raise ValueError("Use a distinct new output path")
    if not keep or len(keep)>200:
        raise ValueError("Expected 1 to 200 reviewed keep intervals")
    last=0.
    filters=[]
    labels=[]
    for i,(a,b) in enumerate(keep):
        if not all(map(math.isfinite,(a,b))) or not last<=a<b<=duration+.001:
            raise ValueError("Invalid keep interval")
        last=b
        filters.extend([f"[0:v:0]trim=start={a}:end={b},setpts=PTS-STARTPTS[v{i}]",f"[0:a:0]atrim=start={a}:end={b},asetpts=PTS-STARTPTS[a{i}]"])
        labels.append(f"[v{i}][a{i}]")
    filters.append("".join(labels)+f"concat=n={len(keep)}:v=1:a=1[v][a]")
    subprocess.run(["ffmpeg","-v","error","-nostdin","-n","-i",str(source),"-filter_complex",";".join(filters),"-map","[v]","-map","[a]","-c:v","libx264","-crf","18","-c:a","aac","-b:a","192k",str(output)],check=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("video",type=Path)
    p.add_argument("--report",type=Path)
    p.add_argument("--threshold",type=float,default=-40)
    p.add_argument("--minimum",type=float,default=.8)
    p.add_argument("--padding",type=float,default=.2)
    p.add_argument("--reviewed-plan",type=Path)
    p.add_argument("--output",type=Path)
    a=p.parse_args()
    if not -70<=a.threshold<=-25 or not .5<=a.minimum<=10 or not .1<=a.padding<=2:
        p.error("Invalid silence settings")
    d=probe(a.video)
    if a.reviewed_plan or a.output:
        if not a.reviewed_plan or not a.output or a.report:
            p.error("Render requires --reviewed-plan and --output only")
        report=json.loads(a.reviewed_plan.read_text())
        if abs(float(report["duration"])-d)>.05:
            p.error("Plan duration differs from source")
        render(a.video,a.output,report["keep"],d)
    else:
        if not a.report:
            p.error("Provide --report")
        report=plan(d,detect(a.video,a.threshold,a.minimum),a.padding)
        with a.report.open("x",encoding="utf-8") as f:
            json.dump(report,f,indent=2,allow_nan=False)

if __name__=="__main__":
    main()
