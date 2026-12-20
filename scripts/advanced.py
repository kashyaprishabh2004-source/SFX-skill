"""Local visual event detection; geometric estimates, not semantic recognition."""
import json, math
from pathlib import Path
import cv2
import numpy as np

EVENTS={'hard_cut':('cinematic-hits','impacts','booms-and-bass'),'flash':('shimmers','cinematic-hits'),'fade':('risers-and-fallers','reverse-whooshes'),'pan':('whooshes','swipes'),'zoom':('bounce-spin-zoom','whooshes'),'rotation':('whooshes','swishes-and-zips'),'foreground_motion':('swishes-and-zips','whooshes')}

def scan(video,sensitivity=1):
    cap=cv2.VideoCapture(str(video)); fps=cap.get(cv2.CAP_PROP_FPS)
    if not cap.isOpened() or not math.isfinite(fps) or fps<=0: raise ValueError('Unreadable video')
    prev=None; rows=[]; i=0; step=max(1,round(fps/15)); last_t=0
    try:
        while True:
            ok,frame=cap.read()
            if not ok: break
            t=i/fps; i+=1
            if (i-1)%step: continue
            h,w=frame.shape[:2]; scale=320/max(h,w); frame=cv2.resize(frame,(max(16,round(w*scale)),max(16,round(h*scale))))
            g=cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY); hist=cv2.calcHist([frame],[0,1,2],None,[8,8,8],[0,256]*3); cv2.normalize(hist,hist,1,0,cv2.NORM_L1)
            r={'time':round(t,4),'brightness':float(g.mean()/255),'kind':None,'strength':0.0}
            if prev is not None:
                pg,ph=prev; diff=float(cv2.absdiff(pg,g).mean()/255); hd=float(cv2.compareHist(ph,hist,cv2.HISTCMP_BHATTACHARYYA)); dt=max(t-last_t,1/fps)
                r.update(diff=diff,hist_distance=hd)
                if diff>.22/sensitivity and hd>.48/sensitivity: r.update(kind='hard_cut',strength=min(1.,(diff+hd)/1.2))
                else:
                    pts=cv2.goodFeaturesToTrack(pg,200,.01,5)
                    if pts is not None and len(pts)>=8:
                        nxt,st,_=cv2.calcOpticalFlowPyrLK(pg,g,pts,None); back,bs,_=cv2.calcOpticalFlowPyrLK(g,pg,nxt,None) if nxt is not None else (None,None,None)
                        if back is not None:
                            mask=(st.ravel()==1)&(bs.ravel()==1)&(np.linalg.norm(back-pts,axis=2).ravel()<1.5); a=pts[mask].reshape(-1,2); b=nxt[mask].reshape(-1,2)
                            if len(a)>=8:
                                M,inliers=cv2.estimateAffinePartial2D(a,b,method=cv2.RANSAC,ransacReprojThreshold=2)
                                if M is not None:
                                    ratio=float(inliers.mean()); s=float(np.hypot(M[0,0],M[1,0])); angle=math.degrees(math.atan2(M[1,0],M[0,0])); center=np.array([g.shape[1]/2,g.shape[0]/2]); shift=M[:,:2]@center+M[:,2]-center; pan=float(np.linalg.norm(shift)/max(g.shape)/dt); zoom=abs(math.log(max(s,1e-6)))/dt; rot=abs(angle)/dt; residual=float(np.percentile(np.linalg.norm(b-(a@M[:,:2].T+M[:,2]),axis=1),85)/max(g.shape)/dt)
                                    r.update(pan=pan,zoom=zoom,rotation=rot,residual=residual,inlier_ratio=ratio)
                                    scores={'pan':pan/.22,'zoom':zoom/.25,'rotation':rot/25,'foreground_motion':residual/.25}; kind=max(scores,key=scores.get)
                                    if scores[kind]*sensitivity>=1 and (ratio>=.55 or kind=='foreground_motion'): r.update(kind=kind,strength=min(1.,scores[kind]/3))
            rows.append(r); prev=(g,hist); last_t=t
    finally: cap.release()
    if not rows: raise ValueError('No frames')
    # Brief luminance excursions returning to baseline are flash candidates.
    for j in range(1,len(rows)-1):
        a,b,c=rows[j-1:j+2]; delta=b['brightness']-(a['brightness']+c['brightness'])/2
        if abs(delta)>.28/sensitivity and abs(a['brightness']-c['brightness'])<.12: b.update(kind='flash',strength=min(1.,abs(delta)*2)); c['kind']=None if c['kind']=='hard_cut' else c['kind']
    # Detect monotonic brightness ramps, including fade to/from black.
    n=max(3,round(.4*fps/step))
    for j in range(n,len(rows)):
        seq=rows[j-n:j+1]; vals=np.array([x['brightness'] for x in seq]); ds=np.diff(vals)
        if abs(vals[-1]-vals[0])>.25/sensitivity and min(vals[0],vals[-1])<.12 and max(np.mean(ds>=-.015),np.mean(ds<=.015))>.85 and not any(x['kind'] in ('hard_cut','flash') for x in seq):
            seq[0].update(kind='fade',strength=.7)
    events=[]; last={}
    for r in rows:
        k=r['kind']; t=r['time']
        if not k: continue
        if t-last.get(k,-99)<.75: last[k]=t; continue
        last[k]=t
        if events and t-events[-1]['time']<.22:
            if k in ('hard_cut','flash') and events[-1]['type'] not in ('hard_cut','flash'): events.pop()
            else: continue
        events.append({'time':t,'type':k,'strength':round(r['strength'],3),'evidence':{a:round(v,4) for a,v in r.items() if a not in ('time','kind','strength')},'method':'local geometric heuristic'})
    return {'duration':i/fps,'fps':fps,'analysis_fps':fps/step,'events':events,'limitations':['Motion estimates are not object or action recognition.','Timing is sampled; variable-frame-rate timestamps are approximate.','Flash/fade and camera movement are heuristic candidates.']}

def select(report,library):
    manifest=json.loads((library/'manifest.json').read_text()); used=set(); cues=[]
    for e in report['events']:
        cats=EVENTS[e['type']]; candidates=[m for m in manifest if m.get('category') in cats and (library/m['file']).is_file() and .08<=m.get('duration',0)<=3 and m.get('peak',0)<.999]
        if not candidates: continue
        target=.3 if e['type'] in ('hard_cut','flash') else .7
        m=min(candidates,key=lambda m:(m['file'] in used,cats.index(m['category']),abs(m['duration']-target),m['file'])); used.add(m['file'])
        cues.append({'time':e['time'],'file':m['file'],'gain_db':-25+round(5*e['strength'],1),'reason':e['type']+' (heuristic)'})
    return cues[:100]
