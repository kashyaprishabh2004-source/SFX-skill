"""Offline ONNX speech and numeric overlay analysis."""

import re
import cv2
import numpy as np


from pathlib import Path
import hashlib
import subprocess
import sys
import tempfile
import zipfile

CACHE = Path.home()/'.cache'/'sfx-perception'
MODELS = {
    'silero-vad': ('6.3','silero_vad/data/silero_vad_16k_op15.onnx',
                   '59892301a48e373121ff29ef512598b4e5ff7ebba1a461e05d490fb3c21b354b'),
    'rapidocr-onnxruntime': ('1.4.4','rapidocr_onnxruntime/models/ch_PP-OCRv4_rec_infer.onnx',
                            '48fc40f24f6d2a207a2b1091d3437eb3cc3eb6b676dc3ef9c37384005483683b'),
}


def model(package, download=False):
    version, member, expected = MODELS[package]
    path = CACHE/Path(member).name
    if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest()==expected:
        return path
    if not download:
        raise ValueError('Run python scripts/perception.py --setup to verify local models')
    CACHE.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
        subprocess.run([sys.executable,'-m','pip','download','--no-deps','--only-binary=:all:',
                        '-d',tmp,package+'=='+version],check=True)
        with zipfile.ZipFile(next(Path(tmp).glob('*.whl'))) as z:
            data = z.read(member)
        if hashlib.sha256(data).hexdigest()!=expected:
            raise ValueError('Unexpected model checksum for '+package)
        staged = Path(tmp)/path.name
        staged.write_bytes(data)
        staged.replace(path)
    return path


def session(package):
    import onnxruntime as ort
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    return ort.InferenceSession(str(model(package)),
                                options, providers=['CPUExecutionProvider'])


def voice(samples):
    net = session('silero-vad')
    state = np.zeros((2,1,128),np.float32)
    signal = np.pad(samples.astype(np.float32)/32768,(64,(-len(samples))%512))
    probs = []
    for i in range(0,len(samples),512):
        p,state = net.run(None,{'input':signal[None,i:i+576], 'state':state,
                                'sr':np.array(16000,np.int64)})
        probs.append(float(p.item()))
    return envelope(np.array(probs or [0.]))


def envelope(prob):
    # 32 ms model windows to the mixer's 30 ms time base.
    level = np.clip((prob-.28)/.72,0,1)
    smooth = np.convolve(np.pad(level,(3,3)),[.05,.1,.16,.27,.22,.14,.06],mode='valid')
    return np.interp(np.arange(0,len(prob)*.032,.03),np.arange(len(prob))*.032,smooth)


def boxes(gray):
    white = (gray>228).astype('uint8')
    merged = cv2.dilate(white,np.ones((2,11),np.uint8))
    count, _, stats, _ = cv2.connectedComponentsWithStats(merged)
    for x,y,w,h,_ in stats[1:]:
        if 10<=h<=36 and 1.2*h<=w<=15*h and w<gray.shape[1]*.85:
            crop = gray[max(0,y-3):y+h+3,x:x+w]
            if .08 < (crop>228).mean() < .54:
                yield int(x),int(y),crop


def recognize(net, crops):
    chars = ['']+net.get_modelmeta().custom_metadata_map['character'].splitlines()+[' ']
    batch = np.ones((len(crops),3,48,320),np.float32)
    for i,crop in enumerate(crops):
        w = min(320,round(crop.shape[1]*48/crop.shape[0]))
        ink = np.clip((crop.astype('float32')-175)/70,0,1)
        batch[i,:,:,:w] = 1-2*cv2.resize(ink,(w,48),interpolation=cv2.INTER_CUBIC)
    result = net.run(None,{'x':batch})[0]
    for row in result:
        ids = row.argmax(axis=1)
        use = (ids!=0)&(ids!=np.r_[-1,ids[:-1]])
        yield ''.join(chars[i] for i in ids[use]),float(row.max(1)[use].mean()) if use.any() else 0.


def scan(stream,fps,rows):
    net = session('rapidocr-onnxruntime')
    candidates = []
    previous = {}
    step = max(1,round(fps/10))

    def flush():
        if not candidates:
            return
        for (n,x,y,crop),(text,score) in zip(candidates,recognize(net,[c[3] for c in candidates])):
            if score>=.68 and re.search('[0-9]',text):
                rows.append((n,x,y,text,round(score,3)))
        candidates.clear()

    for n,gray in enumerate(stream):
        if n%step==0:
            current = {}
            for x,y,crop in boxes(gray):
                # Ignore clipped edge fragments and unchanged patches such as wall signs.
                if x==0 or x+crop.shape[1]>=gray.shape[1]:
                    continue
                key = (x,y,crop.shape)
                current[key] = crop.copy()
                if key in previous and np.mean((previous[key]>228)!=(crop>228))<.012:
                    continue
                candidates.append((n,x,y,crop.copy()))
                if len(candidates)==12:
                    flush()
            previous = current
        yield gray
    flush()


def counters(rows, fps):
    """Group nearby numeric readings, requiring three different values in order."""
    tracks = []
    for n,x,y,text,score in rows:
        match = re.match(r'^\s*([0-9]+(?:[.,][0-9]+)?)',text)
        if not match or score < .75:
            continue
        token = match[1].replace(',','.')
        value = float(token)
        for track in reversed(tracks):
            last = track[-1]
            if 0<n-last[0]<=.35*fps and abs(y-last[2])<=7 and abs(x-last[1])<=18:
                track.append((n,x,y,value,token))
                break
        else:
            tracks.append([(n,x,y,value,token)])
    result = []
    for track in tracks:
        distinct = []
        for row in track:
            if not distinct or row[3]!=distinct[-1][3]:
                distinct.append(row)
        best = []
        for direction in (1,-1):
            run = []
            for r in distinct:
                if run and ((r[3]-run[-1][3])*direction<=0 or r[0]-run[-1][0]>.55*fps):
                    run = []
                run.append(r)
                if len(run)>len(best):
                    best = run.copy()
        if len(best)<3:
            continue
        # Reject a dropped decimal point at the end of a run.
        if len(best)>=4:
            jumps = np.abs(np.diff([r[3] for r in best]))
            if jumps[-1]>8*np.median(jumps[:-1]):
                best.pop()
        ticks = []
        # A stationary zero can precede the animation by half a second.
        for row in best[1:] if best[0][3]==0 else best:
            if not ticks or row[0]-ticks[-1]>=.145*fps:
                ticks.append(row[0])
        if len(ticks)>3:
            ticks = [ticks[0],ticks[len(ticks)//2],ticks[-1]]
        if len(ticks)==1 and best[-1][0]-ticks[0]>=.09*fps:
            ticks.append(best[-1][0])
        if len(ticks)>=2:
            result.append(dict(kind='counter',frame=ticks[0],ticks=ticks,
                               readings=[[r[0],r[4]] for r in best]))
    return sorted(result,key=lambda e:e['frame'])


def refine(events, rows, fps):
    found = []
    for e in counters(rows,fps):
        if all(abs(e['frame']-other['frame'])>.6*fps for other in found):
            found.append(e)
    return sorted(found+[e for e in events if e['kind']!='counter' and not (
        e['kind']=='reveal' and any(abs(e['frame']-t)<.25*fps for c in found for t in c['ticks']))],
        key=lambda e:e['frame'])


if __name__=='__main__':
    if sys.argv[1:]!=['--setup']:
        raise SystemExit('Run with --setup to download and verify the models')
    for package in MODELS:
        model(package,download=True)
        session(package)
        print('Verified',package)


