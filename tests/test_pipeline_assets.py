import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from professional_pipeline import select_assets

class AssetTest(unittest.TestCase):
    def test_available_only(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"whoosh.wav").touch()
            events=[{"time":1,"event":"zoom","suggested_sfx":"whoosh"},{"time":2,"event":"hard_cut","suggested_sfx":"impact"}]
            self.assertEqual(select_assets(events,root),[{"time":1,"file":"whoosh.wav","gain_db":-24,"reason":"zoom"}])
