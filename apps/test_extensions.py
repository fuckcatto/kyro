import unittest,tempfile,sqlite3,io
from pathlib import Path
from unittest.mock import patch
import community,extensions as ext
from PIL import Image
class ExtensionTests(unittest.TestCase):
 def test_share_and_plugin(self):
  c=sqlite3.connect(':memory:');token=community.issue(c,'owner');other=community.issue(c,'other');origin='https://example.test'
  r=community.action(c,'/steam/community/share',{'session':token,'stats':{'games':12,'hours':40,'completed':1,'achievements':15}},origin)
  self.assertIn('Known hours',community.page(c,r['id']));self.assertNotIn('owner',community.page(c,r['id']))
  community.action(c,'/steam/community/delete-share',{'session':other,'id':r['id']},origin);self.assertIsNotNone(community.page(c,r['id']))
  community.action(c,'/steam/community/delete-share',{'session':token,'id':r['id']},origin);self.assertIsNone(community.page(c,r['id']))
  community.action(c,'/steam/community/publish',{'session':token,'manifest':{'id':'test-plugin','name':'Example','filter':{'maxHours':5}}},origin)
  self.assertEqual(community.action(c,'/steam/community/plugins',{},origin)['plugins'],[])
  c.execute('UPDATE plugins SET approved=1');self.assertEqual(len(community.action(c,'/steam/community/plugins',{},origin)['plugins']),1)
  with self.assertRaises(ValueError):community.manifest({'id':'test','name':'Bad','filter':{'code':'x'}})
 def test_artwork(self):
  with tempfile.TemporaryDirectory() as t:
   base=Path(t);sid='76561197960265729';(base/'userdata/1/config/grid').mkdir(parents=True)
   b=io.BytesIO();Image.new('RGB',(16,16)).save(b,'PNG');data=b.getvalue()
   with patch('steam.root',return_value=base):
    self.assertEqual(ext.art_write(sid,'123','portrait',data,base/'backup'),{'portrait':'123p.png'});ext.art_write(sid,'123','portrait',data,base/'backup');self.assertEqual(len(list((base/'backup').iterdir())),1)
 def test_session(self):
  s=[];ext.finish_session(s,{'app':'123','start':100},160);self.assertEqual(s,[{'app':'123','start':100,'end':160}]);ext.finish_session(s,{'app':'123','start':160},170);self.assertEqual(len(s),1)
if __name__=='__main__':unittest.main()
