"""Local Whisper transcription with word timestamps and speech interval proposals."""
import argparse
import json
import math
from pathlib import Path

def normalize(segments, gap=.3):
    words=[]
    dialogue=[]
    for segment in segments:
        for word in segment.words or []:
            start,end=float(word.start),float(word.end)
            if not math.isfinite(start) or not math.isfinite(end) or not 0<=start<end:
                continue
            probability=float(word.probability)
            words.append({"start":start,"end":end,"text":word.word,"probability":probability if math.isfinite(probability) else None})
    words.sort(key=lambda w:w["start"])
    for w in words:
        if dialogue and w["start"]<=dialogue[-1]["end"]+gap:
            dialogue[-1]["end"]=max(dialogue[-1]["end"],w["end"])
            dialogue[-1]["text"]+=w["text"]
        else:
            dialogue.append({"start":w["start"],"end":w["end"],"text":w["text"]})
    return words,dialogue

def transcribe(path, model_path, language=None):
    from faster_whisper import WhisperModel
    if not model_path.is_dir():
        raise ValueError("Provide an existing local CTranslate2 Whisper model directory")
    model=WhisperModel(str(model_path),device="cpu",cpu_threads=2,compute_type="int8",local_files_only=True)
    # Decode with the existing FFmpeg dependency across PyAV API versions.
    import numpy as np
    import subprocess
    raw = subprocess.check_output(["ffmpeg","-v","error","-nostdin","-i",str(path),
                                   "-map","0:a:0","-ar","16000","-ac","1","-f","f32le","-"])
    samples = np.frombuffer(raw, dtype="<f4").copy()
    if not samples.size:
        raise ValueError("Empty audio stream")
    segments,info=model.transcribe(samples,language=language,word_timestamps=True,vad_filter=True,condition_on_previous_text=False)
    words,dialogue=normalize(segments)
    return {"language":info.language,"duration":info.duration,"words":words,"dialogue":dialogue,"review_required":True,"limitations":"Approximate ASR timestamps and speech proposals, not speaker identification or guaranteed dialogue protection. Review before trimming."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("video",type=Path)
    p.add_argument("--model",type=Path,required=True)
    p.add_argument("--language")
    p.add_argument("--report",type=Path,required=True)
    a=p.parse_args()
    if not a.video.is_file() or not a.model.is_dir() or a.report.exists() or a.report.resolve()==a.video.resolve():
        p.error("Use existing input and local model, and a new report path")
    report=transcribe(a.video,a.model,a.language)
    with a.report.open("x",encoding="utf-8") as f:
        json.dump(report,f,ensure_ascii=False,indent=2,allow_nan=False)

if __name__=="__main__":
    main()

