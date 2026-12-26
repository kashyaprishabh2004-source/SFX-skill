"""Explainable edit presets, transition evidence and technical review."""
from collections import Counter
import cv2

# Maximum independent cues per rolling ten seconds, level trim, default mood.
PRESETS = {'balanced': (7,0,'neutral'), 'food': (8,-1,'warm'),
           'real-estate': (4,-3,'calm'), 'dialogue': (3,-4,'calm'),
           'cinematic': (9,0,'dramatic')}
MOODS = ('auto','neutral','warm','calm','dramatic','energetic')


def profile(observations, events, seconds, speech, style='auto', mood='auto'):
    labels = Counter(r.get('object') for r in observations if r.get('confidence',0)>=.75)
    pace = sum(e['kind'] in ('cut','sweep') for e in events)*10/max(seconds,3)
    reason = 'manual'
    if style=='auto':
        if labels['food'] and labels['food']*2>=sum(labels.values()):
            style,reason = 'food','food dominates visual observations'
        elif labels['property'] and labels['property']*2>=sum(labels.values()):
            style,reason = 'real-estate','property tour imagery'
        elif speech>=.55 or (labels['person'] and speech>=.3):
            style,reason = 'dialogue','speech or presenter evidence'
        elif pace>=3 and speech<.3:
            style,reason = 'cinematic','frequent transitions and limited speech'
        else:
            style,reason = 'balanced','no dominant signal'
    limit,trim,default = PRESETS[style]
    if mood=='auto':
        mood = 'energetic' if pace>=5 and style in ('food','cinematic') else default
    return dict(style=style,mood=mood,reason=reason,limit=limit,trim_db=trim,
                transitions_per_10s=round(pace,2),speech_fraction=round(speech,3))


def samples(stream, levels):
    for t,frame in stream:
        levels.append((float(t),float(cv2.cvtColor(cv2.resize(frame,(48,32)),cv2.COLOR_BGR2GRAY).mean())))
        yield t,frame


def transitions(levels):
    out = []
    for i in range(1,len(levels)-1):
        (a,x),(t,y),(b,z) = levels[i-1:i+2]
        if y-max(x,z)>65 and abs(z-x)<18 and b-a<=.35:
            out.append(dict(kind='flash',start=a,end=b))
        if i<2:
            continue
        seq = levels[i-2:i+2]
        delta = [r[1]-l[1] for l,r in zip(seq,seq[1:])]
        if max(delta)<-4 and z<24 and seq[0][1]-z>45:
            kind = 'fade_out'
        elif min(delta)>4 and seq[0][1]<24 and z-seq[0][1]>45:
            kind = 'fade_in'
        else:
            continue
        if out and out[-1]['kind']==kind and out[-1]['end']>=seq[0][0]:
            out[-1]['end'] = b
        else:
            out.append(dict(kind=kind,start=seq[0][0],end=b))
    return out


def budget(layers, profile, fps, context, audit):
    kept = []
    anchors = []
    for item in sorted(layers,key=lambda r: (0 if (r[0],r[3]) in context else
                                            2 if r[1]=='accent' else 1,r[0])):
        n,kind,_,name = item
        if kind=='accent':
            allow = profile['style'] in ('balanced','cinematic') and any(
                p[1]=='sweep' and p[0]==n-round(.115*fps) for p in kept)
        else:
            # Test every rolling window that could include the new anchor.
            nearby = sorted([x for x in anchors if abs(x-n)<10*fps]+[n])
            k = profile['limit']
            allow = all(b-a>=10*fps for a,b in zip(nearby,nearby[k:]))
        if allow:
            kept.append(item)
            if kind!='accent':
                anchors.append(n)
        if audit is not None:
            if not allow:
                for row in audit:
                    if row['frame']==n and row['kind']==kind and row['decision']=='keep':
                        row['decision']='preset density or accent limit'
    return kept


def review(qc,cues,profile):
    penalties = {}
    for warning in qc.get('warnings',[]):
        penalties[warning] = 30 if warning in ('missing video','duration mismatch') else 15
    ordered = sorted(cues,key=lambda c:c['time'])
    repeats = sum(a['file']==b['file'] and b['time']-a['time']<4
                  for a,b in zip(ordered,ordered[1:]))
    if repeats:
        penalties['nearby repeats'] = min(20,5*repeats)
    times = [c['time'] for c in ordered if c['reason']!='accent']
    k = profile['limit']
    if any(b-a<10 for a,b in zip(times,times[k:])):
        penalties['dense cues'] = 10
    return dict(technical_score=max(0,100-sum(penalties.values())),deductions=penalties,
                layers=len(cues),independent_cues=len(times),repeats=repeats)
