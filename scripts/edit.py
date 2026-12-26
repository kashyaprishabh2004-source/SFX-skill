"""Run the local editing stages on a single time base."""
import argparse
import hashlib
import json
import os
from fractions import Fraction
from pathlib import Path
import tempfile
import subprocess

import cv2
import numpy as np
import audio_intelligence as audio
import footage_trim as trim
import motion_graphics
import professional_pipeline as pipeline
import pro
import retake_detection
import semantic
import speech_intelligence
import studio
import edit_style


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1048576),b''):
            h.update(block)
    return h.hexdigest()


def save(path, obj):
    with tempfile.NamedTemporaryFile('w',dir=path.parent,encoding='utf8',delete=False) as f:
        json.dump(obj,f,ensure_ascii=False,allow_nan=False,indent=2)
    Path(f.name).replace(path)


class Run:
    def __init__(self, directory, signature, resume):
        self.root = directory
        state = directory/'run.json'
        if resume:
            if not state.is_file() or json.loads(state.read_text())!=signature:
                raise ValueError('Input, settings or engine changed. Use a new --out directory.')
            if (directory/'final.mp4').exists():
                raise ValueError('Completed output already exists')
        else:
            directory.mkdir(parents=True,exist_ok=False)
            save(state,signature)

    def stage(self,name,fn):
        path = self.root/(name+'.json')
        if path.is_file():
            print('Reusing',name,flush=True)
            return json.loads(path.read_text(encoding='utf8'))
        print('Running',name,flush=True)
        result = fn()
        save(path,result)
        return result


def protect(env, words):
    out = env.copy()
    for word in words:
        if (word.get('probability') or 0)>=.55:
            lo = max(0,int((word['start']-.06)/.03))
            hi = int((word['end']+.12)/.03)+1
            out[lo:hi] = np.maximum(out[lo:hi],.85)
    return out


def graphics(source, fps, width, height, ocr):
    scale = 640/max(width,height)
    stream = pro.frames(source,round(width*scale),round(height*scale))
    if not ocr:
        return pro.inspect(stream,fps)
    import perception
    rows = []
    events = pro.inspect(perception.scan(stream,fps,rows),fps)
    return perception.refine(events,rows,fps)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('video',type=Path)
    p.add_argument('--style',choices=['auto',*edit_style.PRESETS],default='auto')
    p.add_argument('--mood',choices=edit_style.MOODS,default='auto')
    p.add_argument('--quality',choices=['professional'],default='professional')
    p.add_argument('--library',type=Path,default=os.getenv('SFX_LIBRARY','assets/sfx_library'))
    p.add_argument('--out',type=Path,default=Path('sfx-edit'))
    p.add_argument('--model',type=Path,default=os.getenv('SFX_WHISPER_MODEL'))
    p.add_argument('--language')
    p.add_argument('--reference',type=Path)
    p.add_argument('--reviewed-trim',type=Path)
    p.add_argument('--vision',choices=['auto','on','off'],default='auto')
    p.add_argument('--space',choices=['auto','dry','room'],default='auto')
    p.add_argument('--distance-m',type=float,default=1.)
    p.add_argument('--visual-v4',action='store_true')
    p.add_argument('--hand-tracks',type=Path)
    p.add_argument('--resume',action='store_true')
    a = p.parse_args()
    cv2.setNumThreads(2)
    src,root,out = a.video.resolve(),a.library.resolve(),a.out.resolve()
    manifest = root/'manifest.json'
    if not src.is_file() or not manifest.is_file():
        p.error('Use a video file and a library containing manifest.json')
    if a.model and not a.model.is_dir():
        p.error('Use a local CTranslate2 Whisper model folder')
    if a.language and not a.model:
        p.error('--language requires --model')
    import local_vision, perception
    use_clip = a.vision=='on' or (a.vision=='auto' and all(
        (local_vision.ROOT/Path(k).name).exists() for k in local_vision.FILES))
    use_ocr = a.vision=='on' or (a.vision=='auto' and all(
        (perception.CACHE/Path(x[1]).name).exists() for x in perception.MODELS.values()))
    if not .1 <= a.distance_m <= 1000:
        p.error('--distance-m must be between 0.1 and 1000')
    if a.hand_tracks and (a.reviewed_trim or not a.hand_tracks.is_file()):
        p.error('Use an existing hand report on the same untrimmed video')
    features = dict(style=a.style,mood=a.mood,visual_v4=bool(a.visual_v4 or a.hand_tracks),space=a.space,distance_m=a.distance_m,clip=use_clip,ocr=use_ocr,whisper=bool(a.model))
    signature = dict(options={k:str(v) for k,v in vars(a).items() if k not in ('out','resume')},
                     features=features,source=str(src),library=str(root),
                     code={f.name:digest(f) for f in Path(__file__).parent.glob('*.py')},
                     inputs={str(f):digest(f) for f in (src,manifest,a.hand_tracks,a.reviewed_trim,a.reference,
                         root/'phase2/sounds.json') if f and f.is_file()})
    run = Run(out,signature,a.resume)
    if a.reviewed_trim:
        plan = json.loads(a.reviewed_trim.read_text(encoding='utf8'))
        duration = trim.probe(src)
        if abs(plan['duration']-duration)>.05:
            p.error('Reviewed plan duration mismatch')
        if not (out/'trimmed.mp4').exists():
            with tempfile.TemporaryDirectory(dir=out) as tmp:
                part = Path(tmp)/'cut.mp4'
                trim.render(src,part,plan['keep'],duration)
                part.replace(out/'trimmed.mp4')
        src = out/'trimmed.mp4'
    info = pro.probe(src)
    v = next(s for s in info['streams'] if s['codec_type']=='video')
    has_audio = any(s['codec_type']=='audio' for s in info['streams'])
    fps = float(Fraction(v['avg_frame_rate']))
    duration = float(v.get('duration') or info['format']['duration'])
    if not 0<fps or not 0<duration:
        p.error('Invalid video timing')
    words = []
    loudness = None
    if has_audio:
        loudness = run.stage('source-audio',lambda:audio.analyze(src))['integrated_lufs']
        run.stage('trim-proposal',lambda:trim.plan(trim.probe(src),trim.detect(src)))
        if a.model:
            transcript = run.stage('transcript',lambda:speech_intelligence.transcribe(src,a.model,a.language))
            words = transcript['words']
            run.stage('retakes',lambda:retake_detection.detect(transcript['dialogue']))
    if a.reference:
        run.stage('benchmark',lambda:pipeline.compare(src,a.reference))
    events = run.stage('graphics',lambda:graphics(src,fps,*pro.display_size(v),use_ocr))
    def propose():
        levels = []
        motion = motion_graphics.propose(edit_style.samples(motion_graphics.frames(src,10),levels))
        return dict(motion=motion,transitions=edit_style.transitions(levels))
    proposals = run.stage('motion-analysis',propose)
    motion = proposals['motion']
    save(out/'motion.json',motion)
    features = dict(features,transitions=proposals['transitions'])
    observations = run.stage('objects',lambda:local_vision.recognize(src) if use_clip else [])
    if features['visual_v4']:
        import visual_v4
        width,height = pro.display_size(v)
        scale = 640/max(width,height)
        hands = []
        if a.hand_tracks:
            hand_report = json.loads(a.hand_tracks.read_text(encoding='utf8'))
            if hand_report.get('source_sha256') != signature['inputs'][str(src)]:
                p.error("Generate the hand report for this exact input file")
            if abs(hand_report['fps']-fps)>.05 or abs(hand_report['frames']-duration*fps)>2:
                p.error("Hand report video timing mismatch")
            hands = hand_report['gestures']
        data = run.stage('visual-v4',lambda:visual_v4.scan(
            pro.frames(src,round(width*scale),round(height*scale)),fps))
        events,observations = visual_v4.align(data,events,observations,fps,hands)
        for row in observations:
            if 'relative_distance' in row:
                row['distance_m'] = min(1000,a.distance_m*row['relative_distance'])
        save(out/'visual-sync.json',dict(events=events,actions=observations,gestures=hands))
    finish(src,out,root,fps,duration,features,has_audio,words,loudness,events,motion,
           observations,a.reference)


def speaker_scene(observations):
    return bool(observations) and all(
        row['object']=='person' and row['action']=='none' and row['confidence']>=.75
        for row in observations)


def verify_mix(src, tmp, has_audio, duration):
    """Allow one bounded adjustment from the source, retaining the safer result."""
    output = tmp/'final.mp4'
    first = studio.check(output,duration)
    level,peak = first.get('lufs'),first.get('true_peak_dbtp')
    if (duration<3 or level is None or peak is None or not -40<level<0 or
            not -60<peak<=0 or not first.get('warnings') or
            set(first['warnings'])-{'review loudness','review true peak'}):
        return first
    delta = round(max(-4.,min(3.,-14-level,-1.8-peak)),2)
    if abs(delta)<.1:
        return first
    candidate = tmp/'adjusted.mp4'
    try:
        pro.encode_mix(src,tmp/'effects.wav',candidate,has_audio,duration,True,delta)
        second = studio.check(candidate,duration)
    except (OSError,subprocess.CalledProcessError) as error:
        return dict(first,mastering_retry=dict(accepted=False,error=type(error).__name__))
    new_level,new_peak = second.get('lufs'),second.get('true_peak_dbtp')
    accept = (new_level is not None and new_peak is not None and new_peak<=-1
              and not second['warnings'] and
              (peak>-1 or abs(new_level+14)<abs(level+14)))
    if accept:
        candidate.replace(output)
    result = dict(second if accept else first)
    result['mastering_retry'] = dict(initial_lufs=level,initial_peak_dbtp=peak,
                                     adjustment_db=delta,accepted=accept)
    return result


def finish(src,out,root,fps,duration,features,has_audio,words,loudness,events,motion,
           observations,reference=None):
    import perception
    use_ocr = features['ocr']
    manifest = root/"manifest.json"
    # A presenter moving against a textured wall can trigger typography guesses.
    # Keep confirmed counters and camera movement; discard unsupported pop-ups.
    suppressed = 0
    if speaker_scene(observations):
        before = len(events)+len(motion)
        events = [e for e in events if e['kind']!='reveal']
        motion = [m for m in motion if not m['event'].endswith('_candidate')]
        suppressed = before-len(events)-len(motion)
    bed = pro.pcm(src,16000) if has_audio else np.array([],dtype=np.int16)
    env = (perception.voice(bed) if use_ocr else pro.speech(src)) if has_audio else np.zeros(1)
    env = protect(env,words)
    def transition(t):
        return any(x['start']<=t<=x['end'] for x in features.get('transitions',[]))
    events = [e for e in events if e.get('visual_lock') or not transition(e['frame']/fps)]
    motion = [m for m in motion if not transition(m['time'])]
    profile = edit_style.profile(observations,events,duration,float(np.mean(env>.5)),
                                 features.get('style','auto'),features.get('mood','auto'))
    if profile['style']=='dialogue':
        motion = [m for m in motion if not m['event'].endswith('_candidate')]
        events = [e for e in events if e['kind']!='reveal']
    scene = dict(events=[],duration=duration)
    base = semantic.plan(scene,root,observations)
    for cue in base:
        if cue['reason']=='card_reveal':
            cue['reason']='confirmed_card'
    # Keep action-specific sounds ahead of generic motion in the same time window.
    events = [e for e in events if not any(abs(e['frame']/fps-c['time'])<.4 for c in base)]
    for cue in pipeline.select_assets(motion,root):
        t = cue['time']
        if any(abs(t-c['time'])<1.2 for c in base):
            continue
        if any(abs(t-e['frame']/fps)<.8 for e in events):
            continue
        if env[min(len(env)-1,int(t/.03))]>.65 and 'candidate' in cue['reason']:
            continue
        base.append(cue)
    decisions = []
    trim_db = max(-24., min(0., loudness+18)) if loudness is not None and loudness>-65 else 0.
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        tmp = Path(tmp)
        mix,cues = pro.build(events,fps,duration,root,env,base,bed=bed,audit=decisions,
                             studio_mode=True,profile=profile,space=features.get('space','auto'),
                             distance_m=features.get('distance_m',1.), scenes=observations,
                             scratch=tmp/'mix.f32',bed_trim_db=trim_db)
        save(out/'timeline.json',cues)
        save(out/'analysis.json',dict(features=features,profile=profile,unconfirmed_graphics_suppressed=suppressed,bed_trim_db=trim_db,actions=scene.get('observations',[]),
             speech_fraction=float(np.mean(env>.5)),decisions=decisions,duration=duration,
             library_entries=len(json.loads(manifest.read_text(encoding='utf8')))))
        print('Rendering',len(cues),'effects',flush=True)
        try:
            pro.render(src,tmp/'effects.wav',tmp/'final.mp4',has_audio,mix,master_source=loudness is not None and loudness>-65)
        finally:
            del mix
        qc = verify_mix(src,tmp,has_audio,duration)
        qc['review'] = edit_style.review(qc,cues,profile)
        save(out/'quality.json',qc)
        if reference:
            save(out/'output-benchmark.json',pipeline.compare(tmp/'final.mp4',reference))
        (tmp/'effects.wav').replace(out/'effects.wav')
        (tmp/'final.mp4').replace(out/'final.mp4')
    print(out/'final.mp4',features,qc)


if __name__=='__main__':
    main()
