import tempfile, unittest
from pathlib import Path
import steam
class CoverTests(unittest.TestCase):
    def test_cached_cover(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp); cache=base/'appcache/librarycache/620';cache.mkdir(parents=True)
            (cache/'header.jpg').write_bytes(b'\xff\xd8\xffsample')
            self.assertEqual(steam.cached_cover('620',base),(b'\xff\xd8\xffsample','image/jpeg'))
            self.assertIsNone(steam.cached_cover('../620',base))
    def test_corrupt_art_falls_back(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);cache=base/'appcache/librarycache';cache.mkdir(parents=True)
            (cache/'620_header.jpg').write_bytes(b'not an image')
            self.assertIsNone(steam.cached_cover('620',base))
