from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import edit_style as style


class StyleTests(unittest.TestCase):
    def test_profiles(self):
        for label,result in [('property','real-estate'),('food','food'),('person','dialogue')]:
            obs = [dict(object=label,confidence=.9)]
            self.assertEqual(style.profile(obs,[],10,.5)['style'],result)
        self.assertEqual(style.profile([],[],20,.7)['style'],'dialogue')
        self.assertEqual(style.profile([],[],20,.2)['style'],'balanced')
        profile = style.profile([], [dict(kind='cut')]*5,10,0)
        self.assertEqual((profile['style'],profile['mood']),('cinematic','energetic'))
        manual = style.profile([],[],20,.9,'food','dramatic')
        self.assertEqual((manual['style'],manual['mood']),('food','dramatic'))

    def test_transitions(self):
        levels = lambda values: [(i/10,v) for i,v in enumerate(values)]
        for kind,values in [('fade_in',[5,30,50,85]),('fade_out',[120,90,45,10]),('flash',[40,225,42])]:
            self.assertEqual(style.transitions(levels(values))[0]['kind'],kind)
        self.assertEqual(style.transitions(levels([5,6,130,135])),[])

    def test_limit_protects_specific_action(self):
        layers = [(i*30,'cut',0,None) for i in range(8)]
        layers.append((270,'original',0,'chop.wav'))
        prefs = style.profile([],[],10,.8)
        result = style.budget(layers,prefs,30,{(270,'chop.wav'):{}},[])
        self.assertEqual(len(result),3)
        self.assertIn(layers[-1],result)

    def test_review(self):
        cues = [dict(time=t,file='a',reason='cut') for t in (1,2)]
        result = style.review(dict(warnings=['review loudness']),cues,dict(limit=3))
        self.assertEqual(result['technical_score'],80)
        self.assertEqual(result['repeats'],1)
