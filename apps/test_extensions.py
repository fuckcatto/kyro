import unittest,tempfile,sqlite3,io
from pathlib import Path
from unittest.mock import patch
import extensions as ext
from PIL import Image
class ExtensionTests(unittest.TestCase):
 def test_artwork(self):
  with tempfile.TemporaryDirectory() as t:
   base=Path(t);sid='76561197960265729';(base/'userdata/1/config/grid').mkdir(parents=True)
   b=io.BytesIO();Image.new('RGB',(16,16)).save(b,'PNG');data=b.getvalue()
   with patch('steam.root',return_value=base):
    self.assertEqual(ext.art_write(sid,'123','portrait',data,base/'backup'),{'portrait':'123p.png'});ext.art_write(sid,'123','portrait',data,base/'backup');self.assertEqual(len(list((base/'backup').iterdir())),1)
 def test_session(self):
  s=[];ext.finish_session(s,{'app':'123','start':100},160);self.assertEqual(s,[{'app':'123','start':100,'end':160}]);ext.finish_session(s,{'app':'123','start':160},170);self.assertEqual(len(s),1)
if __name__=='__main__':unittest.main()
