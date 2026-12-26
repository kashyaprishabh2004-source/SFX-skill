import sys
from pathlib import Path
import unittest
import cv2
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import hand_tracks
import visual_v4 as vision


class VisionTests(unittest.TestCase):
    def test_camera(self):
        rng = np.random.default_rng(7)
        frame = rng.integers(0,256,(240,320),dtype=np.uint8)
        for zoom,angle,kind in [(.012,0,'zoom_in'),(-.012,0,'zoom_out'),
                                (0,1,'counterclockwise'),(0,-1,'clockwise')]:
            seq = (cv2.warpAffine(frame,cv2.getRotationMatrix2D((160,120),angle*i,1+zoom*i),
                                  (320,240)) for i in range(12))
            data = vision.scan(seq,30)
            self.assertEqual(data['camera'][0]['kind'],kind)
            events,_ = vision.align(data,[],[],30)
            self.assertTrue(events[0]['visual_lock'])
        self.assertEqual(vision.scan([frame]*8,30)['camera'],[])

    def test_foreground(self):
        rng = np.random.default_rng(3)
        bg = rng.integers(0,256,(320,480),dtype=np.uint8)
        patch = rng.integers(0,256,(84,84),dtype=np.uint8)
        frames = []
        for i in range(12):
            image = bg.copy()
            image[80:164,50+i*6:134+i*6] = patch
            frames.append(image)
        data = vision.scan(frames,30)
        self.assertTrue(data['tracks'])
        self.assertFalse(data['camera'])

    def test_refinement(self):
        track = [[i,.7,.4,.12,s] for i,s in enumerate([3,4,8,2])]
        data = dict(camera=[],tracks=[track])
        row = dict(time=0,action='food_chop')
        _,rows = vision.align(data,[],[row],30)
        self.assertEqual(rows[0]['time'],2/30)
        self.assertEqual(rows[0]['relative_distance'],2)
        data['tracks'].append(track)
        self.assertEqual(vision.align(data,[],[row],30)[1],[row])

    def test_gestures(self):
        samples = [(i,.2+i*.06,.45,.7 if i<3 else .2) for i in range(6)]
        actions = hand_tracks.gestures(samples,30)
        self.assertEqual([a['kind'] for a in actions],['pinch','swipe_right'])
        self.assertEqual(vision.align(dict(camera=[],tracks=[]),[],[],30,actions),([],[]))
