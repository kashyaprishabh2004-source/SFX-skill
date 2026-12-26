"""Optional local onset tracking, asset ranking and encoded-output checks."""
import json
import math
from pathlib import Path
import re
import subprocess

import numpy as np


def beats(samples):
    """Return observed bass attacks only when a regular pulse is supported."""
    x = np.asarray(samples,dtype=np.float32)
    if x.size<64000:
        return []
    windows = np.lib.stride_tricks.sliding_window_view(x,640)[::160]
    taper = np.hanning(640)
    power = np.concatenate([np.linalg.norm(np.fft.rfft(w*taper)[:,2:8],axis=1)
                            for w in np.array_split(windows,1+len(windows)//500)])
    flux = np.maximum(np.diff(power,prepend=0),0)
    if not flux.max():
        return []
    flux = np.minimum(flux, max(np.percentile(flux,99),flux.max()*.05))
    flux -= flux.mean()
    norm = float(flux@flux)
    if norm<=0:
        return []
    lag,score = max(((i,float(flux[i:]@flux[:-i])/norm) for i in range(32,91)),
                    key=lambda z:z[1])
    if score<.22:
        return []
    phase = max(range(lag),key=lambda i:flux[i::lag].mean())
    times = []
    for i in range(phase,len(flux),lag):
        lo = max(0,i-3)
        j = lo+int(np.argmax(flux[lo:i+4]))
        if flux[j]>.8*flux.std():
            times.append((j+2)/100)
    return times if len(times)>=max(5,.5*len(flux)/lag) else []


def snap(t,kind,pulses,fps):
    if not pulses or kind not in ('sweep','accent'):
        return t
    b = min(pulses,key=lambda x:abs(x-t))
    return b if abs(b-t)<=min(.045,1/fps) else t


def rank(kind, candidates, library, previous, recent, frame, fps, strength, speech):
    """Require an appropriate filename, duration and local asset before ranking."""
    target = dict(counter=.038,reveal=.075,sweep=.50,accent=.42,cut=.22)[kind]
    if kind == 'sweep':
        target = .32 if strength >= 19 else .65 if strength < 12 else .50
    rules = {
        'counter': r'^(click[0-9]+|click-(button|tap|clip)-(soft|medium))$',
        'reveal': r'^pop-(small|medium|large)-in$',
        'sweep': r'^(whoosh-(fast|medium)-(medium|soft)|swipe-(medium|fast)-soft|swish-soft|daedal_whoosh_\d+_(airy|soft)_0\.[345]s_center)$',
        'accent': r'^(impact-(light|medium|deep)-soft|boom-hit-soft|hit)$',
        'cut': r'^(impact-(light|medium|heavy)-(soft|firm)|hit)$'}
    scores = []
    for m in candidates:
        name = m['file']
        if not re.fullmatch(rules[kind],Path(name).stem.lower()):
            continue
        duration = float(m.get('duration',0))
        if not (.012<=duration<=1.65 and .005<=float(m.get('peak',0))<=1):
            continue
        if kind=='counter' and duration>.095:
            continue
        path = (library/name).resolve()
        if not path.is_relative_to(library) or not path.is_file():
            continue
        pack = name.split('/')[0]
        effective = duration
        if pack=='daedal':
            effective = float(Path(name).stem.split('_')[-2][:-1])
        cost = abs(math.log(effective/target))
        cost += 1.15*(previous==pack)
        if name in recent:
            cost += 3*max(.2,1-(frame-recent[name])/(fps*30))
        if 'boom-hit' in name:
            cost += -1.2 if strength>=20 and speech<.6 else 2
        if speech>.65 and 'soft' in name:
            cost -= .25
        scores.append((cost,name))
    return [name for _,name in sorted(scores)]


def check(path, expected):
    info = json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams',
                '-show_format','-of','json',str(path)]))
    cmd = ['ffmpeg','-hide_banner','-nostats','-i',str(path),'-vn','-af',
           'ebur128=peak=true:framelog=verbose','-f','null','-']
    log = subprocess.run(cmd,stderr=subprocess.PIPE,check=True).stderr.decode(errors='replace')
    def value(pattern):
        values = re.findall(pattern,log)
        return float(values[-1]) if values else None
    loudness = value(r'I:\s+(-?[\d.]+) LUFS')
    peak = value(r'Peak:\s+(-?[\d.]+) dBFS')
    duration = float(info['format']['duration'])
    issues = []
    if abs(duration-expected)>.08:
        issues.append('duration mismatch')
    if loudness is None or abs(loudness+14)>1.5:
        issues.append('review loudness')
    if peak is None or peak>-1:
        issues.append('review true peak')
    if not any(s['codec_type']=='video' for s in info['streams']):
        issues.append('missing video')
    return dict(lufs=loudness,true_peak_dbtp=peak,duration=duration,warnings=issues)
