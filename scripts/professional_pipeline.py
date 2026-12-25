"""Local reference benchmark and reviewed editing pipeline."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
import audio_intelligence as audio
import footage_trim as trim
import timeline_alignment as alignment
import motion_graphics as motion

def compare(raw, reference, fps=2):
    rt,r=alignment.sample(raw,fps)
    et,e=alignment.sample(reference,fps)
    matches=alignment.align(r,e)
    return {"raw_duration":trim.probe(raw),"reference_duration":trim.probe(reference),
            "raw_audio":audio.analyze(raw),"reference_audio":audio.analyze(reference),
            "alignment":{"matched_fraction":len(matches)/len(et),"matches":[{"raw_time":rt[i],"edited_time":et[j],"similarity":s} for j,i,s in matches]},
            "trim_plan":trim.plan(trim.probe(raw),trim.detect(raw)),
            "reference_motion":motion.propose(motion.frames(reference,10)),
            "limitations":"Heuristic matches and mixed audio metrics, not an editorial quality score."}

def select_assets(events, library):
    """Rank manifest entries or fall back to a legacy four-file library."""
    if (library/'manifest.json').is_file():
        import intelligent
        mapping = {'whoosh':'pan','impact':'hard_cut','tick':'text_pop','pop':'text_pop','riser':'fade'}
        rows = [dict(time=e['time'],type=mapping[e['suggested_sfx']],
                     strength=max(.35,min(1,float(e.get('changed_fraction',.5)))))
                for e in events if e['suggested_sfx'] in mapping]
        report = dict(events=rows,duration=max((e['time'] for e in rows),default=0)+5)
        cues = intelligent.select(report,library)
        reasons = {e['time']:e['event'] for e in events}
        for cue in cues:
            cue['reason'] = reasons[cue['time']]
        return cues
    names={"whoosh":"whoosh.wav","impact":"impact.wav","tick":"pop.wav","pop":"pop.wav","riser":"riser.wav"}
    cues=[]
    for event in events:
        name=names.get(event["suggested_sfx"])
        if name and (library/name).is_file() and (library/name).resolve().is_relative_to(library.resolve()):
            cues.append({"time":event["time"],"file":name,"gain_db":-24,"reason":event["event"]})
    return cues

def write(path,data):
    with path.open("x",encoding="utf-8") as f:
        json.dump(data,f,indent=2,allow_nan=False)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("raw",type=Path)
    p.add_argument("reference",type=Path)
    p.add_argument("--workdir",type=Path,required=True)
    p.add_argument("--reviewed-trim",type=Path)
    p.add_argument("--reviewed-cues",type=Path)
    p.add_argument("--library",type=Path)
    a=p.parse_args()
    if a.reviewed_cues and not a.library:
        p.error("Reviewed cues require an explicit approved library")
    a.workdir.mkdir(parents=True,exist_ok=False)
    report=compare(a.raw,a.reference)
    write(a.workdir/"benchmark.json",report)
    write(a.workdir/"trim.json",report["trim_plan"])
    source=a.raw
    if a.reviewed_trim:
        plan=json.loads(a.reviewed_trim.read_text())
        d=trim.probe(source)
        if abs(float(plan["duration"])-d)>.05:
            p.error("Trim plan duration mismatch")
        output=a.workdir/"trimmed.mp4"
        trim.render(source,output,plan["keep"],d)
        source=output
    events=motion.propose(motion.frames(source,10))
    write(a.workdir/"motion.json",events)
    if a.library:
        write(a.workdir/"suggested-cues.json",select_assets(events,a.library))
    if a.reviewed_cues:
        output=a.workdir/"edited.mp4"
        subprocess.run([sys.executable,str(Path(__file__).with_name("mix.py")),str(source),str(a.reviewed_cues),"--library",str(a.library),"--output",str(output),"--stem",str(a.workdir/"effects.wav"),"--duck","--target-lufs","-16"],check=True)
        write(a.workdir/"output-benchmark.json",compare(output,a.reference))

if __name__=="__main__":
    main()

