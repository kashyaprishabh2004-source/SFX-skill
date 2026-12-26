"""CPU CLIP scene classification with temporal checks. No network during inference."""
import argparse
import hashlib
import math
import os
from pathlib import Path
import tempfile
import urllib.request

import cv2
import numpy as np

ROOT = Path(os.environ.get('SFX_MODEL_DIR', Path.home()/'.cache'/'sfx-clip'))
BASE = 'https://huggingface.co/Xenova/clip-vit-base-patch32/resolve/main/'
FILES = {
    'tokenizer.json': 'f7f3b7af117d467b58374797691a6438d3e6b9e9cef800dfd5dced7f697a90cd',
    'onnx/text_model_quantized.onnx': '73baab855d406190da9faa498cfedf65f15cf309f4cc7385b7b032e6d08e5c3a',
    'onnx/vision_model_quantized.onnx': '583fd1110a514667812fee7d684952aaf82a99b959760c8d7dca7e0ab9839299',
}
# Include silent alternatives so the model can abstain.
CLASSES = [
    ('person','none','a talking presenter speaking to the camera'),
    ('graphics','none','text on a screen, a diagram, slides or animated graphics'),
    ('room','none','an indoor scene, furniture and objects'),
    ('outdoors','none','an outdoor landscape or street'),
    ('food','none','prepared food on a plate'),
    ('water','none','still water, a glass or a bottle on a table'),
    ('water','water_pour','a stream of water pouring from a bottle into a glass'),
    ('water','tap_running','running water from a faucet into a sink'),
    ('water','splash','a big splash of water with droplets flying everywhere'),
    ('fire','fire_burning','bright flames of a burning campfire or fireplace'),
    ('food','food_frying','food sizzling in bubbling oil in a frying pan'),
    ('food','food_chop','hands chopping vegetables with a knife on a cutting board'),
    ('food','food_bite','a person biting into crunchy food with their teeth'),
    ('glass','glass_clink','two drinking glasses touching during a toast'),
    ('glass','glass_slide','a hand sliding a glass across a tabletop'),
    ('wood','wood_slide','hands pushing a wooden block across a surface'),
    ('property','none','a real estate listing photo of a staged home interior for sale'),
    ('property','none','a full exterior view of a residential house in a property tour'),
    ('water','none','a sink with a closed faucet and no flowing water'),
]


def valid(path, digest):
    if not path.is_file():
        return False
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1048576), b''):
            h.update(chunk)
    return h.hexdigest() == digest


def models(root, download=False):
    paths = []
    for remote, digest in FILES.items():
        path = root/Path(remote).name
        if not valid(path, digest):
            if not download:
                raise ValueError('Missing or invalid CLIP assets. Run python scripts/local_vision.py --setup')
            root.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=root, delete=False) as f:
                tmp = Path(f.name)
            try:
                with urllib.request.urlopen(BASE+remote, timeout=120) as src, tmp.open('wb') as out:
                    for chunk in iter(lambda: src.read(1048576), b''):
                        out.write(chunk)
                if not valid(tmp, digest):
                    raise ValueError('Model checksum mismatch: '+remote)
                tmp.replace(path)
            finally:
                tmp.unlink(missing_ok=True)
        paths.append(str(path))
    return paths


def normalize(x):
    return x/np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-8)


def classifier(root):
    import onnxruntime as ort
    from tokenizers import Tokenizer
    tok, text, image = models(root)
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2

    def session(path):
        return ort.InferenceSession(path, options, providers=['CPUExecutionProvider'])

    tokenizer = Tokenizer.from_file(tok)
    tokenizer.enable_padding(pad_id=0)
    batch = tokenizer.encode_batch(['a photo of '+p for _,_,p in CLASSES])
    encoder = session(text)
    feed = dict(input_ids=np.array([x.ids for x in batch], np.int64),
                attention_mask=np.array([x.attention_mask for x in batch], np.int64))
    labels = normalize(encoder.run(['text_embeds'], {i.name:feed[i.name] for i in encoder.get_inputs()})[0])
    del encoder
    net = session(image)

    def predict(frame):
        h,w = frame.shape[:2]
        side = min(h,w)
        y,x = (h-side)//2, (w-side)//2
        crop = cv2.resize(frame[y:y+side,x:x+side], (224,224), interpolation=cv2.INTER_CUBIC)
        rgb = crop[:,:,::-1]/255.
        data = (rgb-[.48145466,.4578275,.40821073])/[.26862954,.26130258,.27577711]
        vector = net.run(['image_embeds'], {'pixel_values':data.transpose(2,0,1)[None].astype('float32')})[0]
        scores = (normalize(vector) @ labels.T)[0]
        prob = np.exp(100*(scores-scores.max()))
        return int(scores.argmax()), float(prob.max()/prob.sum())
    return predict


def observations(samples):
    rows = []
    previous = None
    emitted = False
    for t, idx, score, movement in samples:
        obj, action, prompt = CLASSES[idx]
        if previous and previous[1] == idx:
            start, _, first, _ = previous
            if emitted:
                if score >= .75 and .008 <= movement < .32:
                    rows[-1]['end'] = t
                else:
                    emitted = False
                previous = (t,idx,score,movement)
                continue
            if obj == 'graphics' and start > 0 and previous[3] >= .04 and min(score, first) >= .80:
                action = 'card_reveal'
            if action != 'none' and min(score, first) >= .75 and .008 <= movement < .32:
                emitted = True
                rows.append(dict(time=start, object=obj, action=action,
                                 confidence=round(min(score,first),5), end=t, motion=round(movement,5),
                                 evidence=f'CLIP consecutive frames: {prompt}, change {movement:.3f}'))
            elif action != 'none':
                rows.append(dict(time=t, object=obj, action='none', confidence=score,
                                 evidence='Insufficient motion or score for '+action))
        else:
            emitted = False
            rows.append(dict(time=t, object=obj, action='none', confidence=score,
                             evidence='CLIP candidate: '+prompt))
        previous = (t,idx,score,movement)
    return rows


def recognize(video, root=ROOT):
    predict = classifier(root)
    cap = cv2.VideoCapture(str(video))
    samples = []
    prev = None
    try:
        fps = cap.get(cv2.CAP_PROP_FPS)
        if not cap.isOpened() or not math.isfinite(fps) or fps <= 0:
            raise ValueError('Cannot decode video')
        step = max(1, round(fps/2))
        i = 0
        while cap.grab():
            if i % step == 0:
                ok, frame = cap.retrieve()
                if not ok:
                    raise ValueError('Cannot decode sampled frame')
                gray = cv2.resize(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY),(64,64))
                motion = 0 if prev is None else float(cv2.absdiff(prev,gray).mean()/255)
                samples.append((round(i/fps,4), *predict(frame), motion))
                prev = gray
            i += 1
    finally:
        cap.release()
    if not samples:
        raise ValueError('No frames sampled')
    return observations(samples)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--setup', action='store_true', required=True)
    parser.parse_args()
    models(ROOT, download=True)
    classifier(ROOT)
    print('Verified CPU CLIP models in', ROOT)
