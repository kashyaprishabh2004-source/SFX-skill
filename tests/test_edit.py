import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import numpy as np

SCRIPTS=Path(__file__).resolve().parents[1]/'scripts'
sys.path.insert(0,str(SCRIPTS))
import edit
import professional_pipeline as pipeline


class EditTests(unittest.TestCase):
    def test_rollback_and_resume(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'job'
            r=edit.Run(out,{'source':'a'},False)
            r.stage('motion',lambda:[3])
            self.assertEqual(edit.Run(out,{'source':'a'},True).stage('motion',lambda:1/0),[3])
            with self.assertRaises(ValueError):
                edit.Run(out,{'source':'b'},True)
            (out/'final.mp4').touch()
            with self.assertRaises(ValueError):
                edit.Run(out,{'source':'a'},True)

    def test_word_protection(self):
        env=edit.protect(np.zeros(100),[dict(start=.3,end=.6,probability=.9)])
        self.assertEqual(env[0],0)
        self.assertEqual(env[12],.85)
        self.assertEqual(env[32],0)

    def test_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/'soft-whoosh.wav').touch()
            edit.save(root/'manifest.json',[dict(file='soft-whoosh.wav',duration=.5,
                    peak=.5,category='whooshes',license='CC0-1.0')])
            result=pipeline.select_assets([dict(event='swipe',suggested_sfx='whoosh',time=2)],root)
            self.assertEqual(result[0]['file'],'soft-whoosh.wav')

    def test_cli_no_audio(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            video=root/'silent.mp4'
            subprocess.run(['ffmpeg','-loglevel','error','-f','lavfi','-i','color=s=128x128:d=1',
                            '-c:v','mpeg4',str(video)],check=True)
            edit.save(root/'manifest.json',[])
            out=root/'out'
            subprocess.run([sys.executable,str(SCRIPTS/'cli.py'),'edit',str(video),
                            '--out',str(out),'--library',d,'--vision','off'],check=True)
            self.assertTrue((out/'final.mp4').is_file())
            self.assertEqual(json.loads((out/'timeline.json').read_text()),[])

    def test_phone_rotation(self):
        v=dict(width=848,height=480,side_data_list=[dict(rotation=-90)])
        self.assertEqual(edit.pro.display_size(v),(480,848))
        self.assertEqual(edit.pro.display_size(dict(width=848,height=480)),(848,480))

    def test_presenter_guard(self):
        person = dict(object='person',action='none',confidence=.94)
        self.assertTrue(edit.speaker_scene([person]))
        self.assertFalse(edit.speaker_scene([]))
        self.assertFalse(edit.speaker_scene([person,dict(person,object='graphics')]))
        self.assertFalse(edit.speaker_scene([dict(person,action='food_bite')]))

    def test_neural_audio_render(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            edit.save(root/'manifest.json',[])
            with patch('perception.voice',return_value=np.zeros(10)) as voice, \
                 patch('pro.pcm',return_value=np.zeros(16000)), \
                 patch('pro.render') as render, patch('studio.check',return_value={}):
                def create_files(src,stem,output,*args,**kwargs):
                    stem.touch()
                    output.touch()
                render.side_effect = create_files
                edit.finish(root/'test.mp4',root,root,30,1,dict(ocr=True),True,[],
                            -24,[],[],[])
                voice.assert_called_once()
                self.assertTrue((root/'final.mp4').exists())
