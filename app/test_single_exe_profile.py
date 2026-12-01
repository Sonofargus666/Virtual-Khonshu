import json, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from khonshu_state_store import read_private_state

class SingleExeProfile(unittest.TestCase):
    def test_extracted_bundle_and_existing_local_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); extracted=root/'temp'/'_MEI123'; extracted.mkdir(parents=True)
            installed=root/'download'/'Virtual_Khonshu'; installed.mkdir(parents=True)
            profile=root/'profile'/'khonshu_state.json'; profile.parent.mkdir()
            seed={'app_version':'2.28.30'}
            (extracted/'khonshu_state_seed.json').write_text(json.dumps(seed))
            with patch.object(sys,'frozen',True,create=True), patch.object(sys,'executable',str(installed/'Virtual Khonshu.exe')):
                self.assertEqual(read_private_state(extracted,profile),(seed,'bundled seed'))
                legacy={'devotion':21}
                (installed/'khonshu_state.json').write_text(json.dumps(legacy))
                result,origin=read_private_state(extracted,profile)
                self.assertEqual(result,legacy);self.assertTrue(origin.startswith('migrated from'))
                profile.write_text(json.dumps({'devotion':42}))
                self.assertEqual(read_private_state(extracted,profile),({'devotion':42},'current'))
