"""Optional local motion analysis. All frame indices are zero based."""
import math
import cv2
import numpy as np


def measure(prev, image):
    """Separate global similarity transform from independently moving features."""
    key = cv2.goodFeaturesToTrack(prev, 240, .012, 5)
    if key is None or len(key)<12:
        return None, []
    nxt, ok, err = cv2.calcOpticalFlowPyrLK(prev, image, key, None, winSize=(17,17), maxLevel=2)
    good = (ok.ravel()>0) & (err.ravel()<24)
    a, b = key[good,0], nxt[good,0]
    if len(a)<12:
        return None, []
    matrix, mask = cv2.estimateAffinePartial2D(a,b, ransacReprojThreshold=1.25)
    if matrix is None or mask.mean()<.55:
        return None, []
    h,w = image.shape
    cover = np.ptp(a[mask.ravel()>0],axis=0)
    if cover[0]<w*.5 or cover[1]<h*.5:
        return None, []
    scale = math.hypot(*matrix[:,0])
    angle = math.degrees(math.atan2(matrix[1,0],matrix[0,0]))
    if not .88<scale<1.12 or abs(angle)>12:
        return None, []
    predicted = a @ matrix[:,:2].T + matrix[:,2]
    moving = np.linalg.norm(b-predicted,axis=1)>1.6
    pts = b[moving]
    blobs = []
    if len(pts)>=4:
        canvas = np.zeros_like(image)
        for x,y in pts:
            cv2.circle(canvas,(round(float(x)),round(float(y))),10,255,-1)
        for contour in cv2.findContours(canvas,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)[0]:
            x,y,bw,bh = cv2.boundingRect(contour)
            inside = (pts[:,0]>=x)&(pts[:,0]<x+bw)&(pts[:,1]>=y)&(pts[:,1]<y+bh)
            if inside.sum()<4:
                continue
            speed = np.median(np.linalg.norm((b-predicted)[moving][inside],axis=1))
            blobs.append((round((x+bw/2)/w,4),round((y+bh/2)/h,4),
                          round(math.sqrt(bw*bh/(w*h)),4),round(float(speed),3)))
    return (scale,angle), blobs


def scan(frames,fps):
    previous = None
    tracks, moves = [], []
    run = []
    def flush():
        if len(run)<max(3,round(.12*fps)):
            return
        zoom = math.prod(r[1] for r in run)
        rotation = sum(r[2] for r in run)
        if abs(zoom-1)<.055 and abs(rotation)<4:
            return
        kind = ('zoom_in' if zoom>1 else 'zoom_out') if abs(zoom-1)*75>abs(rotation) else (
            'clockwise' if rotation>0 else 'counterclockwise')
        peak = max(run,key=lambda r:abs(r[1]-1)*75+abs(r[2]))
        moves.append(dict(kind=kind,start=run[0][0],end=run[-1][0],frame=peak[0],
                          scale=round(zoom,4),degrees=round(rotation,2)))
    active = []
    for n,gray in enumerate(frames):
        image = cv2.resize(gray,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)
        if previous is None:
            previous = image
            continue
        transform, blobs = measure(previous,image)
        previous = image
        if transform is None:
            active = []
        scale, degrees = transform or (1.,0.)
        if abs(scale-1)>=.002 or abs(degrees)>=.16:
            if run and ((scale-1)*(run[-1][1]-1)<-.00001 or degrees*run[-1][2]<-.1):
                flush()
                run.clear()
            run.append((n,scale,degrees))
        else:
            flush()
            run.clear()
        updated = []
        for x,y,size,speed in sorted(blobs,key=lambda b:-b[2]):
            choices = [(math.hypot(x-t[-1][1],y-t[-1][2]),i) for i,t in enumerate(active)]
            if choices and min(choices)[0]<.13:
                track = active.pop(min(choices)[1])
            else:
                track = []
                tracks.append(track)
            track.append([n,x,y,size,speed])
            updated.append(track)
        active = updated
    flush()
    return dict(camera=moves,tracks=[t for t in tracks if len(t)>=3])


def align(data,events,observations,fps,gestures=()):
    """Refine only locally confirmed actions. A gesture alone never adds sound."""
    events = [dict(e) for e in events]
    for move in data['camera']:
        near = [e for e in events if e['kind'] in ('sweep','cut') and
                move['start']-2<=e['frame']<=move['end']+2]
        if len(near)>1 or any(e['kind']=='cut' and not move['start']<=e['frame']<=move['end']
                              for e in near):
            continue
        cue = dict(kind='sweep',frame=move['frame'],pan=0,change=12,visual_lock=True)
        if near:
            near[0].update(cue)
        else:
            events.append(cue)
    rows = []
    for obs in observations:
        row = dict(obs)
        rows.append(row)
        if row.get('action') not in ('food_chop','glass_clink','glass_slide','wood_slide','food_bite'):
            continue
        start = row['time']*fps
        options = []
        for track in data['tracks']:
            section = [p for p in track if start-.10*fps<=p[0]<=start+.35*fps]
            if len(section)>=3:
                options.append(section)
        if len(options)!=1:
            continue
        section = options[0]
        peak = max(section,key=lambda p:p[4])
        frame = peak[0]
        # One unstable contour should not move the sound or change its level.
        neighborhood = [p for p in section if abs(p[0]-frame)<=2]
        x = float(np.median([p[1] for p in neighborhood]))
        size = float(np.median([p[3] for p in section]))
        # Feature cluster size is a relative depth proxy, never metric depth.
        if size<=0 or not math.isfinite(size):
            continue
        row['relative_distance'] = round(float(np.clip(.24/size,1,2)),3)
        row['screen_x'] = x
        pinch = [g for g in gestures if g['kind']=='pinch' and abs(g['frame']-frame)<=fps*.1
                 and abs(g['x']-x)<.13]
        if pinch and row['action'] in ('glass_slide','wood_slide'):
            frame = pinch[0]['frame']
        if 0<=frame/fps<row.get('end',float('inf')):
            row['time'] = frame/fps
            row['track_frame'] = frame
    return sorted(events,key=lambda e:e['frame']), rows
