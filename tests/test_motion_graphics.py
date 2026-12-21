import sys
import unittest
from pathlib import Path
import numpy as np
import cv2
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from motion_graphics import classify,propose

class MotionTests(unittest.TestCase):
    def test_static(self):
        a=np.zeros((180,320,3),np.uint8)
        self.assertIsNone(classify(a,a))
    def test_cut_and_spacing(self):
        a=np.zeros((180,320,3),np.uint8)
        b=np.full_like(a,255)
        self.assertEqual(classify(a,b)[0],"hard_cut")
        events=propose([(0,a),(.1,b),(.2,a),(.6,b)])
        self.assertEqual(len(events),2)
        self.assertTrue(all(e["review_required"] for e in events))
    def test_zoom_swipe(self):
        rng=np.random.default_rng(12)
        a=np.zeros((180,320,3),np.uint8)
        for x,y in rng.integers([30,30],[290,150],size=(80,2)):
            cv2.circle(a,(int(x),int(y)),3,(255,255,255),-1)
        zoom=cv2.warpAffine(a,cv2.getRotationMatrix2D((160,90),0,1.12),(320,180))
        swipe=cv2.warpAffine(a,np.float32([[1,0,18],[0,1,0]]),(320,180))
        self.assertEqual(classify(a,zoom)[0],"zoom")
        self.assertEqual(classify(a,swipe)[0],"swipe")
