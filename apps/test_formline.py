import tempfile, unittest, json, os, threading, urllib.request, urllib.error
from pathlib import Path
import steam
class SteamTest(unittest.TestCase):
 def test_scan_multiple_libraries(self):
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp)/'Steam';extra=Path(temp)/'Other';(root/'steamapps').mkdir(parents=True);(extra/'steamapps').mkdir(parents=True);(root/'config').mkdir()
   (root/'steamapps/libraryfolders.vdf').write_text('"libraryfolders" { "0" { "path" "'+str(root)+'" } "1" { "path" "'+str(extra)+'" } }')
   (root/'config/loginusers.vdf').write_text('"users" { "76561198000000001" { "PersonaName" "Test" "MostRecent" "1" } }')
   for p,i in [(root,10),(extra,20)]:
    (p/f'steamapps/appmanifest_{i}.acf').write_text(f'"AppState" {{ "appid" "{i}" "name" "Game {i}" "SizeOnDisk" "100" "LastPlayed" "42" "installdir" "Game{i}" }}')
   found=steam.scan(root);self.assertEqual({g['id'] for g in found['games']},{'10','20'});self.assertEqual(found['steamid'],'76561198000000001')
 def test_vdf(self):self.assertEqual(steam.vdf('"a" { "b" "c" }'),{'a':{'b':'c'}})
class BrokerTest(unittest.TestCase):
 def test_pairing(self):
  import auth_broker as a
  with tempfile.TemporaryDirectory() as temp:
   a.DB=str(Path(temp)/'test.db');p=a.begin();self.assertEqual(a.poll(p['pair'],'invalid')['status'],'expired');self.assertEqual(a.poll(p['pair'],p['key'])['status'],'pending')
   with a.db() as c:c.execute('UPDATE pairs SET status=?,user=? WHERE pair=?',('connected',json.dumps({'id':'1','username':'Test'}),p['pair']))
   self.assertEqual(a.poll(p['pair'],p['key'])['user']['id'],'1');self.assertEqual(a.poll(p['pair'],p['key'])['status'],'expired')
if __name__=='__main__':unittest.main()
