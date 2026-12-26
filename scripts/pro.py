"""Local frame-based graphics pass and dialogue-aware stereo mixer for short edits."""
import argparse
from fractions import Fraction
import json
import math
from pathlib import Path
import subprocess
import wave

import cv2
import numpy as np
import webrtcvad

RATE = 48000


def probe(video):
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams',
        '-show_format','-of','json',str(video)]))


def display_size(video_stream):
    # FFmpeg autorotates decoded frames before applying scale.
    rotation = next((r['rotation'] for r in video_stream.get('side_data_list',[])
                     if 'rotation' in r),video_stream.get('tags',{}).get('rotate',0))
    w,h = video_stream['width'],video_stream['height']
    return (h,w) if int(float(rotation))%180==90 else (w,h)


def frames(video, w, h):
    cmd = ['ffmpeg','-v','error','-nostdin','-threads','4','-i',str(video),
           '-map','0:v:0','-vf',f'scale={w}:{h}','-fps_mode','passthrough',
           '-pix_fmt','gray','-f','rawvideo','-']
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        while True:
            buf = proc.stdout.read(w*h)
            if not buf:
                break
            yield np.frombuffer(buf,np.uint8).reshape(h,w)
        if proc.wait():
            raise ValueError('Video decoding failed')


def line_mask(gray):
    # Bright, compact text bands. Track their position independently of the background.
    mask = gray > 232
    ys = np.flatnonzero(mask.sum(1)>6)
    rows = []
    for band in np.split(ys, np.flatnonzero(np.diff(ys)>2)+1):
        if len(band)<7 or len(band)>34:
            continue
        y = band[0]
        roi = mask[y:band[-1]+1]
        xs = np.flatnonzero(roi.any(0))
        width = xs[-1]-xs[0]+1
        if not 26 <= width < gray.shape[1]*.78:
            continue
        ink = roi[:,xs[0]:xs[-1]+1]
        if not .11 < ink.mean() < .87:
            continue
        thumb = cv2.resize(ink.astype('float32'),(64,16),interpolation=cv2.INTER_AREA)
        rows.append((int(y),int(xs[0]),int(width),thumb))
    return rows


def inspect(stream, fps):
    prev = None
    history, motion, changes, reveals, pans = [], [], [], [], []
    pending = []
    hold = max(2, round(.20*fps))
    for n, gray in enumerate(stream):
        rows = line_mask(gray)
        # Confirm stable geometry, but anchor sound to the first visible frame.
        keep = []
        for start, ry, rx, rw in pending:
            if any(abs(y-ry)<4 and abs(x-rx)<6 and abs(w-rw)<7 for y,x,w,_ in rows):
                if n-start>=hold:
                    reveals.append((start,ry))
                else:
                    keep.append((start,ry,rx,rw))
        pending = keep
        diff = cv2.absdiff(gray,prev).mean() if prev is not None else 0
        motion.append(diff)
        pan = 0.
        if diff>4 and prev is not None:
            shift, response = cv2.phaseCorrelate(prev.astype('float32'),gray.astype('float32'))
            if response>.12:
                pan = float(np.clip(shift[0]/12,-1,1))
        pans.append(pan)
        if diff<4 and history:
            for y,x,width,ink in rows:
                match = [r for r in history[-1] if abs(r[0]-y)<4 and abs(r[1]-x)<6 and abs(r[2]-width)<7]
                if match:
                    delta = np.abs(match[0][3]-ink)
                    # A changing group of glyphs alongside a stable suffix.
                    if delta[:,:31].mean()>.050 and delta[:,35:].mean()<.035 and width>=55:
                        changes.append((n,y))
                elif width>44 and not any(abs(r[0]-y)<10 for old in history for r in old):
                    pending.append((n,y,x,width))
        history.append(rows)
        history = history[-max(2,round(.25*fps)):]
        prev = gray
    events = []
    m = np.array(motion)
    if not len(m):
        raise ValueError('No video frames')
    for n in np.argsort(-m):
        n = int(n)
        if m[n]<max(5.5,np.median(m)*2.1):
            break
        if any(abs(e['frame']-n)<1.65*fps for e in events):
            continue
        if m[n]<25 and np.count_nonzero(m[max(0,n-3):n+4]>4)<3:
            continue
        events.append(dict(frame=n,kind='cut' if m[n]>28 else 'sweep',
                           pan=float(np.median(pans[max(0,n-2):n+3])),change=round(float(m[n]),2)))
    # Validate candidates across multiple frames, then keep one accent per run.
    for n,y in changes:
        group = [i for i,j in changes if n<=i<n+.75*fps and abs(j-y)<6]
        if len(set(group))>=3 and group[-1]-n>=.13*fps and all(
                abs(n-e['frame'])>fps*(3.5 if e['kind']=='counter' else .45) for e in events):
            events.append(dict(frame=n,kind='counter',ticks=sorted(set(group))))
    for n,y in reveals:
        if all(abs(n-e['frame'])>fps*(1.6 if e['kind']=='reveal' else .65) for e in events):
            events.append(dict(frame=n,kind='reveal'))
    return sorted(events,key=lambda e:e['frame'])


def pcm(path, rate=RATE, limit=None):
    cmd = ['ffmpeg','-v','error','-nostdin','-i',str(path),'-map','0:a:0']
    if limit:
        cmd += ['-t',str(limit)]
    data = subprocess.check_output(cmd+['-ar',str(rate),'-ac','1','-f','s16le','-'])
    return np.frombuffer(data,'<i2')


def speech(video):
    samples = pcm(video,16000)
    detector = webrtcvad.Vad(2)
    flags = [detector.is_speech(samples[i:i+480].tobytes(),16000)
             for i in range(0,len(samples)-479,480)]
    if not flags:
        return np.zeros(1)
    # Extend speech by 60 ms before and 150 ms after, then smooth the envelope.
    expanded = np.max(np.lib.stride_tricks.sliding_window_view(
        np.pad(np.array(flags,float),(5,2)),8),axis=1)
    return np.convolve(np.pad(expanded,2,mode='edge'),[.1,.2,.4,.2,.1],mode='valid')


POOLS = {
    'sweep': ('whooshes/whoosh-medium-soft','swipes/swipe-medium-soft',
              'whooshes/whoosh-medium-medium','swishes-and-zips/swish-soft',
              'whooshes/whoosh-fast-soft','swipes/swipe-slow-soft'),
    'reveal': ('pops/pop-small-in','pops/pop-medium-in','pops/pop-large-in'),
    'counter': ('interface/click-button-soft','interface/click-tap-medium','interface/click-button-medium'),
    'cut': ('impacts/impact-medium-soft','impacts/impact-light-firm','impacts/impact-heavy-soft'),
    'accent': ('impacts/impact-deep-soft','impacts/impact-medium-soft','impacts/impact-light-soft'),
}
TARGET = {'sweep':-25,'reveal':-26,'counter':-32,'cut':-26,'accent':-32}


def sequence(events, fps):
    layers = []
    for event in events:
        kind = event['kind']
        n = event['frame']
        if kind=='counter':
            last = -math.inf
            for tick in event['ticks']:
                if tick-last >= .09*fps:
                    layers.append((tick,kind,0))
                    last = tick
        else:
            layers.append((n,kind,event.get('pan',0)))
            if kind=='sweep' and event['change']>=12:
                layers.append((n+round(.115*fps),'accent',0))
    return sorted(layers)


def balance(layers, events, fps, envelope, bed, *, studio_mode=False):
    """Choose sparse anchors first, then admit supporting accents."""
    strength = {e['frame']:e.get('change',0) for e in events if e['kind']=='sweep'}
    first = {tick:e['frame'] for e in events if e['kind']=='counter' for tick in e['ticks']}
    priority = {'cut':0,'original':1,'sweep':2,'counter':3,'reveal':4,'accent':5}
    selected, decisions, used = [], [], set()
    levels = {}
    samples = np.asarray(bed,dtype=np.float32)/32768
    if samples.size:
        # Ignore silent tails when estimating the normal programme level.
        blocks = np.pad(samples,(0,(-len(samples))%1600)).reshape(-1,1600)
        rms = np.sqrt(np.mean(blocks**2,axis=1))
        reference = max(.003,float(np.percentile(rms,70)))
    for item in sorted(layers,key=lambda x:(priority[x[1]],-strength.get(x[0],0),x[0])):
        n,kind,_,_ = item
        t = n/fps
        voice = float(np.interp(t/.03,np.arange(len(envelope)),envelope))
        trim = {'counter':-3,'reveal':-2,'accent':-2}.get(kind,0)
        reason = None
        if samples.size:
            mid = round(t*16000)
            window = samples[max(0,mid-960):mid+960]
            local = float(np.sqrt(np.mean(window**2))) if window.size else 0.
            ratio = local/reference
            if ratio<.15 and kind in ('counter','reveal','accent'):
                reason = 'quiet passage'
            trim += max(-6,min(0,20*math.log10(max(.001,ratio))))
        if kind=='accent':
            parent = n-round(.115*fps)
            if studio_mode and voice>.5:
                reason = 'protect dialogue'
            elif strength.get(parent,0)<(17 if voice>.5 else 14) or not any(
                    x[0]==parent and x[1]=='sweep' for x in selected):
                reason = 'no strong parent sweep'
        elif kind=='sweep' and strength.get(n,0)<(9 if voice>.5 else 7):
            reason = 'weak motion'
        elif kind=='counter' and first[n] in used:
            reason = 'count already marked'
        if kind!='accent':
            radius = .95 if voice>.5 else .65
            if any(abs(x[0]-n)<radius*fps for x in selected):
                reason = 'near stronger cue'
            if kind=='counter' and any(x[1]=='counter' and abs(x[0]-n)<2.1*fps for x in selected):
                reason = 'recent tick'
        if not reason:
            selected.append(item)
            levels[n,kind] = trim
            if kind=='counter':
                used.add(first[n])
        decisions.append(dict(frame=n,kind=kind,decision=reason or 'keep',trim_db=round(trim,2)))
    return selected,levels,decisions


def build(events, fps, length, root, envelope, base=(), *, bed=None, audit=None, studio_mode=False, scratch=None, bed_trim_db=0., space='auto', distance_m=1., scenes=(), profile=None):
    catalog = json.loads((root/'manifest.json').read_text(encoding='utf-8'))
    if (root/'phase2/sounds.json').is_file():
        catalog.extend(json.loads((root/'phase2/sounds.json').read_text(encoding='utf-8')))
    allowed = {x['file'] for x in catalog if x.get('license')}
    layers = [(frame,kind,pan,None) for frame,kind,pan in sequence(events,fps)]
    context = {}
    for c in base:
        n = round(c['time']*fps)
        if c.get('reason') in ('card_reveal','cut','reveal','counter','sweep','accent'):
            continue
        if any(abs(n-f)<.35*fps for f,*_ in layers):
            continue
        if 'context_trim_db' in c:
            context[n,c['file']] = c
        layers.append((n,'original',0,c['file']))
    levels = {}
    if bed is not None:
        layers,levels,decisions = balance(layers,events,fps,envelope,bed,studio_mode=studio_mode)
        if audit is not None:
            audit.extend(decisions)
    if profile:
        import edit_style
        layers = edit_style.budget(layers,profile,fps,context,audit)
        bed_trim_db += profile['trim_db']
    shape = (round(length*RATE),2)
    mix = (np.memmap(scratch,dtype=np.float32,mode='w+',shape=shape)
           if scratch is not None else np.zeros(shape,np.float32))
    cues, cache, recent = [], {}, {}
    root = root.resolve()
    previous = {}
    if studio_mode:
        import studio
        import sound_design
        pulses = studio.beats(bed if bed is not None else [])
        candidates = [m for m in catalog if m.get('license') and m.get('file')]
        changes = {e['frame']:e.get('change',0) for e in events}
    for frame,kind,direction,custom in sorted(layers):
        names = [custom] if custom else ['wyzowl/'+s+'.wav' for s in POOLS[kind]]
        options = [s for s in names if s in allowed and (root/s).resolve().is_relative_to(root)
                   and (root/s).is_file()]
        if studio_mode and not custom:
            strength = changes.get(frame-round(.115*fps) if kind=='accent' else frame,0)
            confidence = float(np.interp(frame/fps/.03,np.arange(len(envelope)),envelope))
            ranked = studio.rank(kind,candidates,root,previous.get(kind),recent,frame,fps,strength,confidence)
            if ranked:
                fresh = [s for s in ranked if s not in recent or frame-recent[s]>=fps*4]
                pool = fresh or ranked
                if profile:
                    hints = {'calm':('soft','airy'), 'warm':('soft','medium'),
                             'energetic':('fast','firm'), 'dramatic':('deep','heavy','boom')}
                    words = hints.get(profile['mood'],())
                    preferred = [s for s in pool[:5] if any(w in Path(s).stem for w in words)]
                    pool = preferred or pool
                options = pool[:1]
        if not options:
            raise ValueError('Missing licensed audio for '+kind)
        name = min(options,key=lambda s:recent.get(s,-1))
        recent[name] = frame
        previous[kind] = name.split("/")[0]
        if name not in cache:
            if len(cache)>=32:
                cache.pop(next(iter(cache)))
            cache[name] = pcm(root/name,limit=5).astype(np.float32)/32768
        x = cache[name]
        if not x.size or not np.any(x):
            raise ValueError('Empty or silent effect: '+name)
        target = frame/fps
        if studio_mode:
            # Move both layers by the same amount to preserve their visual spacing.
            parent = frame-round(.115*fps) if kind=='accent' else frame
            source_kind = 'sweep' if kind=='accent' else kind
            if not any(e.get('visual_lock') and e['frame']==parent for e in events):
                target += studio.snap(parent/fps,source_kind,pulses,fps)-parent/fps
            if target>=length:
                target = frame/fps
        detail = context.get((frame, custom))
        if detail:
            target = float(detail['time'])
            if studio_mode and detail.get('sustain') and detail['reason'] in ('food_frying','fire_burning'):
                x = sound_design.texture(x, max(1,round(min(length-target,detail['sustain'])*RATE)), RATE)
            else:
                x = x[:max(1,round(detail['duration']*RATE))]
        anchor = round(target*RATE)
        peak = int(np.argmax(np.abs(x))) if not custom else 0
        if studio_mode and not custom and len(x)>RATE:
            # Remove the long low-level tails on library sweeps without moving the peak.
            lo,hi = max(0,peak-int(.36*RATE)),peak+int(.46*RATE)
            x = x[lo:hi].copy()
            peak -= lo
            if lo:
                x[:480] *= np.linspace(0,1,480)
        start = max(0,anchor-peak)
        if start>=len(mix):
            continue
        a = x[max(0,peak-anchor):][:len(mix)-start].copy()
        if not len(a):
            continue
        fade = min(len(a)//4,round(.012*RATE))
        if fade:
            a[-fade:] *= np.linspace(1,0,fade)
        t = (start+np.arange(len(a)))/RATE
        depth = 5
        if studio_mode:
            depth = {'original':6, 'sweep':8, 'accent':9, 'cut':8}.get(kind,7)
        duck = depth*np.interp(t/.03,np.arange(len(envelope)),envelope)
        active = x[np.abs(x)>.1*np.max(np.abs(x))]
        gain = min(6, TARGET.get(kind,-26)-20*np.log10(np.sqrt(np.mean(active**2))),
                   -11-20*np.log10(np.max(np.abs(x))))
        gain += levels.get((frame,kind),0) + bed_trim_db
        if detail:
            gain = min(gain + detail['context_trim_db'], detail['gain_db'])
        if studio_mode:
            distance = (detail or {}).get('distance_m', distance_m)
            distance_trim = -min(24.,20*math.log10(max(1.,distance)))
            gain += distance_trim
        a *= 10**((gain-duck)/20)
        if studio_mode:
            scene = max((r for r in scenes if r.get('object') in ('room','outdoors')
                         and 0<=target-r['time']<=3),
                        key=lambda r:r['time'],default={})
            room = space=='room' or (space=='auto' and scene.get('object')=='room'
                                    and scene.get('confidence',0)>=.8)
            position = None
            if detail and 'screen_x' in detail:
                position = (detail['screen_x']-.5)*1.4
            if kind=='accent':
                direction = next((e.get('pan',0) for e in events if e['frame']==parent and e['kind']=='sweep'),0)
            body = kind=='accent' and strength>=19 and np.max(duck)<4.5
            if body:
                low = sound_design.impact_body(a,RATE)
                a[:len(low)] += low
            stereo,pan_start,pan_end = sound_design.spatialize(a,direction,kind,room,RATE,position)
            if room and fade:
                stereo[-fade:] *= np.linspace(1,0,fade)[:,None]
            mix[start:start+len(a)] += stereo
        else:
            pan = np.linspace(-.42*direction,.42*direction,len(a))
            mix[start:start+len(a),0] += a*np.sqrt(1-pan)
            mix[start:start+len(a),1] += a*np.sqrt(1+pan)
            pan_end = pan[-1]
        cues.append(dict(time=round(start/RATE,6),file=name,reason=kind,frame=frame,
                         duration=round(len(a)/RATE,6),gain_db=round(float(gain),2),
                         duck_db=round(float(duck.mean()),2),pan_end=round(float(pan_end),3)))
        if studio_mode:
            cues[-1].update(pan_start=round(pan_start,3),space='room' if room else 'dry',
                            impact_body=bool(body),distance_trim_db=round(distance_trim,2),looped=len(x)>len(cache[name]))
            if detail:
                cues[-1]['action'] = detail['reason']
                cues[-1]['context_trim_db'] = detail['context_trim_db']
            cues[-1]['anchor_time'] = round(target,6)
            cues[-1]['beat_shift_ms'] = 0 if detail else round((target-frame/fps)*1000,2)
    peak = max(float(np.max(np.abs(mix[i:i+RATE]))) for i in range(0,len(mix),RATE))
    if peak>.8:
        mix *= .8/peak
    return mix,cues


def render(video, stem, output, audio, mix, master_source=False):
    with wave.open(str(stem),'wb') as w:
        w.setparams((2,2,RATE,0,'NONE',''))
        for i in range(0,len(mix),RATE):
            w.writeframesraw((mix[i:i+RATE]*32767).astype('<i2').tobytes())
    encode_mix(video,stem,output,audio,len(mix)/RATE,
               len(mix)>=3*RATE and (np.any(mix) or master_source))


def encode_mix(video,stem,output,audio,duration,normalize,adjust_db=0.):
    source = ('[0:a:0]apad[bed];[1:a][bed]amix=inputs=2:duration=first:normalize=0,'
              if audio else '[1:a]')
    adjust = f',volume={adjust_db:.3f}dB' if adjust_db else ''
    mastering = ('loudnorm=I=-14:TP=-1.8:LRA=9,alimiter=limit=0.60:level=0:latency=1' if normalize
                 else 'alimiter=limit=0.8:level=0:latency=1')
    filters = source+mastering+',aresample=48000'+adjust+'[out]'
    subprocess.run(['ffmpeg','-v','error','-n','-nostdin','-i',str(video),'-i',str(stem),
                    '-filter_complex',filters,'-map','0:v:0','-map','[out]','-c:v','copy',
                    '-c:a','aac','-b:a','256k','-t',str(duration),str(output)],check=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('video',type=Path)
    p.add_argument('--library',type=Path,default=Path(__file__).resolve().parents[1]/'assets/sfx_library')
    p.add_argument('--base',type=Path,help='Optional semantic timeline from auto.py')
    p.add_argument('--out',type=Path,default=Path('pro-edit'),help='New output directory')
    p.add_argument('--intelligence',action='store_true',help='Enable local Silero VAD and numeric OCR')
    p.add_argument('--balanced', action='store_true', help='Reduce repetitions and leave quiet passages clear')
    p.add_argument('--studio',action='store_true',help='Balanced selection, beat matching and encoded audio checks')
    a = p.parse_args()
    if a.studio:
        a.balanced = True
    if a.out.exists():
        p.error('Choose a new output directory')
    info = probe(a.video)
    v = next(x for x in info['streams'] if x['codec_type']=='video')
    audio = any(x['codec_type']=='audio' for x in info['streams'])
    fps = float(Fraction(v['avg_frame_rate']))
    length = float(v.get('duration') or info['format']['duration'])
    width,height = display_size(v)
    scale = 640/max(width,height)
    cv2.setNumThreads(2)
    stream = frames(a.video,round(width*scale),round(height*scale))
    if a.intelligence:
        import perception
        env = perception.voice(pcm(a.video,16000)) if audio else np.zeros(1)
        rows = []
        events = inspect(perception.scan(stream,fps,rows),fps)
        events = perception.refine(events,rows,fps)
    else:
        events = inspect(stream,fps)
        env = speech(a.video) if audio else np.zeros(1)
    base = json.loads(a.base.read_text(encoding='utf-8')) if a.base else []
    decisions = []
    bed = (pcm(a.video,16000) if audio else []) if a.balanced else None
    mix,cues = build(events,fps,length,a.library,env,base,bed=bed,audit=decisions,studio_mode=a.studio)
    a.out.mkdir(parents=True)
    (a.out/'timeline.json').write_text(json.dumps(cues,indent=2))
    report = dict(intelligence=a.intelligence,fps=fps,duration=length,events=events,speech_fraction=float(np.mean(env>.5)))
    if a.balanced:
        report['decisions'] = decisions
    (a.out/'analysis.json').write_text(json.dumps(report,indent=2))
    render(a.video,a.out/'effects.wav',a.out/'final.mp4',audio,mix)
    if a.studio:
        import studio
        qc = studio.check(a.out/'final.mp4',length)
        (a.out/'quality.json').write_text(json.dumps(qc,indent=2))
        print(qc)
    print(f'{len(cues)} layers rendered in {a.out}')


if __name__=='__main__':
    main()
