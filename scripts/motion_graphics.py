"""Experimental motion-event proposals, not semantic text recognition."""
import argparse
import json
from pathlib import Path
import cv2
import numpy as np

SFX = {"zoom":"whoosh","swipe":"whoosh","hard_cut":"impact","typography_candidate":"tick","graphic_popup_candidate":"pop","reveal_candidate":"riser"}

def classify(a,b):
    a,b = [cv2.resize(x,(320,180)) for x in (a,b)]
    g,h = [cv2.cvtColor(x,cv2.COLOR_BGR2GRAY) for x in (a,b)]
    delta = cv2.absdiff(g,h)
    changed = float(np.mean(delta>25))
    if changed < .008:
        return None
    points=cv2.goodFeaturesToTrack(g,150,.01,7)
    if points is not None and len(points)>=8:
        nxt,status,_=cv2.calcOpticalFlowPyrLK(g,h,points,None)
        if nxt is not None and status is not None:
            good=status.ravel()==1
            if good.sum()>=8:
                matrix,inliers=cv2.estimateAffinePartial2D(points[good],nxt[good],method=cv2.RANSAC)
                if matrix is not None and inliers is not None and inliers.mean()>.65:
                    scale=float(np.hypot(matrix[0,0],matrix[1,0]))
                    if abs(scale-1)>.035:
                        return "zoom",changed
                    if abs(matrix[0,2])>12 and abs(matrix[1,2])<8:
                        return "swipe",changed
    if changed>.65:
        return "hard_cut",changed
    edges1=cv2.Canny(g,70,150)
    edges2=cv2.Canny(h,70,150)
    new_edges=(edges2>0)&(edges1==0)&(delta>25)
    if changed<.35 and new_edges.mean()>.008:
        mask=(delta>25).astype(np.uint8)
        mask=cv2.morphologyEx(mask,cv2.MORPH_CLOSE,np.ones((3,11),np.uint8))
        contours,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
        if any(w>25 and 5<=hh<=45 and w/hh>2.5 for x,y,w,hh in map(cv2.boundingRect,contours)):
            return "typography_candidate",changed
        return "graphic_popup_candidate",changed
    if .08<changed<.65 and float(h.mean()-g.mean())>12:
        return "reveal_candidate",changed
    return None

def propose(frames, cooldown=.35):
    previous=None
    last=-float("inf")
    events=[]
    for t,frame in frames:
        if previous is not None:
            result=classify(previous,frame)
            if result and t-last>=cooldown:
                kind,change=result
                events.append({"time":round(t,3),"event":kind,"changed_fraction":round(change,4),"suggested_sfx":SFX[kind],"review_required":True})
                last=t
        previous=frame
    return events

def frames(path,fps):
    cap=cv2.VideoCapture(str(path))
    try:
        rate=cap.get(cv2.CAP_PROP_FPS)
        if not cap.isOpened() or not np.isfinite(rate) or rate<=0:
            raise ValueError("Cannot open video")
        step=max(1,round(rate/fps))
        i=0
        while True:
            ok=cap.grab()
            if not ok:
                break
            if i%step==0:
                ok,frame=cap.retrieve()
                if ok:
                    yield i/rate,frame
            i+=1
    finally:
        cap.release()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("video",type=Path)
    p.add_argument("--fps",type=float,default=10)
    p.add_argument("--report",type=Path,required=True)
    a=p.parse_args()
    if not 2<=a.fps<=30:
        p.error("fps must be 2 to 30")
    events=propose(frames(a.video,a.fps))
    with a.report.open("x",encoding="utf-8") as f:
        json.dump({"events":events,"requested_fps":a.fps,"limitations":"Heuristic proposals only. Camera movement can resemble transitions; typography is not OCR; timestamps approximate. No automatic SFX rendering."},f,indent=2)

if __name__=="__main__":
    main()
