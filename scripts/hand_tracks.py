"""Optional hand landmark pass. Run in a separate MediaPipe environment."""
import argparse
import json
import hashlib
import math
from pathlib import Path


def gestures(samples, fps):
    result = []
    history = []
    closed = None
    for n,x,y,gap in samples:
        if history and (n-history[-1][0] > .15*fps or math.dist((x,y),history[-1][1:])>.22):
            history = []
            closed = None
        if gap<.32 and closed is False:
            result.append(dict(frame=n,kind='pinch',x=x))
        if gap<.32 or gap>.56:
            closed = gap<.32
        history = [p for p in history if n-p[0]<=.4*fps]
        history.append((n,x,y))
        dx = x-history[0][1]
        if len(history)>=4 and abs(dx)>.23 and abs(y-history[0][2])<.12:
            result.append(dict(frame=n,kind='swipe_right' if dx>0 else 'swipe_left',x=x))
            history = []
    return result


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1048576),b''):
            h.update(block)
    return h.hexdigest()


def analyze(path):
    import cv2
    import mediapipe as mp
    cap = cv2.VideoCapture(str(path))
    fps = cap.get(cv2.CAP_PROP_FPS)
    samples = []
    n = 0
    try:
        with mp.solutions.hands.Hands(max_num_hands=1,model_complexity=0,
                                     min_detection_confidence=.65,min_tracking_confidence=.6) as hands:
            while True:
                ok,image = cap.read()
                if not ok:
                    break
                n += 1
                scale = min(1,640/max(image.shape[:2]))
                image = cv2.resize(image,None,fx=scale,fy=scale)
                result = hands.process(cv2.cvtColor(image,cv2.COLOR_BGR2RGB))
                if not result.multi_hand_landmarks:
                    continue
                pts = result.multi_hand_landmarks[0].landmark
                def point(i):
                    return pts[i].x*image.shape[1],pts[i].y*image.shape[0]
                gap = math.dist(point(4),point(8))/max(1,math.dist(point(5),point(17)))
                samples.append((n-1,round(pts[9].x,4),round(pts[9].y,4),gap))
    finally:
        cap.release()
    if not n or not 0<fps:
        raise ValueError("Video decode failed")
    return dict(source_sha256=digest(path),fps=fps,frames=n,detected_frames=len(samples),gestures=gestures(samples,fps))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video",type=Path)
    parser.add_argument("output",type=Path)
    args = parser.parse_args()
    data = analyze(args.video)
    with args.output.open("x",encoding="utf8") as stream:
        json.dump(data,stream,indent=2)
    print(data['detected_frames'], "frames with a hand,",len(data['gestures']),"gesture candidates")
