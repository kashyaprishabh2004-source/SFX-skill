"""Conservative monotonic visual alignment of raw and edited video samples."""
import argparse
import json
import math
from pathlib import Path
import cv2
import numpy as np

def sample(path, fps, limit=1800):
    cap = cv2.VideoCapture(str(path))
    try:
        rate = cap.get(cv2.CAP_PROP_FPS)
        count = cap.get(cv2.CAP_PROP_FRAME_COUNT)
        if not cap.isOpened() or not math.isfinite(rate) or rate <= 0 or not math.isfinite(count) or count <= 0:
            raise ValueError("Cannot read video metadata")
        if count / rate * fps > limit:
            raise ValueError("Too many samples; reduce --fps")
        times, features = [], []
        for t in np.arange(0, count / rate, 1 / fps):
            cap.set(cv2.CAP_PROP_POS_MSEC, float(t)*1000)
            ok, frame = cap.read()
            if not ok:
                continue
            h,w = frame.shape[:2]
            crop = frame[h//5:4*h//5,w//5:4*w//5]
            gray = cv2.resize(cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY),(24,24),interpolation=cv2.INTER_AREA).astype(np.float32).ravel()
            gray -= gray.mean()
            norm = np.linalg.norm(gray)
            features.append(gray / max(float(norm), 1e-6))
            times.append(float(t))
        if not times:
            raise ValueError("No decodable samples")
        return times, np.stack(features)
    finally:
        cap.release()

def align(raw, edited, threshold=0.85, margin=0.04):
    """Match unique visual samples in chronological order; abstain on ambiguity."""
    scores = np.asarray(edited) @ np.asarray(raw).T
    candidates = []
    for j,row in enumerate(scores):
        i = int(np.argmax(row))
        # Ignore immediate neighbors when estimating ambiguity.
        alternatives = np.concatenate((row[:max(0,i-2)],row[i+3:]))
        second = float(alternatives.max()) if alternatives.size else -1.0
        if row[i] >= threshold and row[i]-second >= margin:
            candidates.append((j,i,float(row[i])))
    # Longest strictly increasing sequence, weighted by similarity.
    weights = [c[2] for c in candidates]
    prev = [-1]*len(candidates)
    for k,(_,i,s) in enumerate(candidates):
        for l in range(k):
            if candidates[l][1] < i and weights[l]+s > weights[k]:
                weights[k],prev[k] = weights[l]+s,l
    if not weights:
        return []
    k = int(np.argmax(weights))
    result = []
    while k >= 0:
        result.append(candidates[k])
        k = prev[k]
    return result[::-1]

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("raw",type=Path)
    p.add_argument("edited",type=Path)
    p.add_argument("--fps",type=float,default=2)
    p.add_argument("--report",type=Path,required=True)
    a=p.parse_args()
    if not 0.25 <= a.fps <= 8:
        p.error("fps must be 0.25 to 8")
    rt,r=sample(a.raw,a.fps)
    et,e=sample(a.edited,a.fps)
    matches=align(r,e)
    used={j for j,_,_ in matches}
    report={"sample_fps":a.fps,"matches":[{"edited_time":et[j],"raw_time":rt[i],"similarity":s} for j,i,s in matches],"unmatched_edited_times":[t for j,t in enumerate(et) if j not in used],"matched_fraction":len(matches)/len(et),"limitations":"Approximate sample matches, not exact cut boundaries. Similarity is not calibrated confidence. Repeated shots, overlays, zooms, B-roll and reordered footage may be unmatched. Review manually before using."}
    with a.report.open("x",encoding="utf-8") as f:
        json.dump(report,f,indent=2,allow_nan=False)

if __name__=="__main__":
    main()
