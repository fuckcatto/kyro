import copy, tempfile, unittest, json
from pathlib import Path
from unittest.mock import patch
import app, steam

class PolishTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        for obj,name,value in [(app,'STATE',Path(self.tmp.name)/'state.json'),(app,'state',copy.deepcopy(app.DEFAULT)),(app,'credentials',{'key':'a'*32,'sid':'76561198000000001','grid':'','community':''})]:
            m=patch.object(obj,name,value);m.start();self.addCleanup(m.stop)
    def test_sync_preserves_online_fields(self):
        local={'path':'Steam','steamid':app.credentials['sid'],'accounts':[],'games':[{'id':'1','name':'Game','installed':True,'last':0,'minutes':None,'folder':'test'}]}
        remote=[{'id':'1','name':'Game','installed':False,'last':200,'minutes':300},{'id':'2','name':'Remote','installed':False,'last':500,'minutes':600}]
        with patch('steam.scan',return_value=local),patch('steam.owned',return_value=remote):
            app.sync(True);app.sync(False)
        self.assertEqual(app.state['games'][0]['last'],200);self.assertEqual(app.state['games'][0]['minutes'],300);self.assertTrue(app.state['games'][0]['owned']);self.assertEqual(len(app.state['games']),2)
    def test_steam_missing_does_not_mark_all_uninstalled(self):
        app.state['games']=[{'id':'1','name':'Game','installed':True}]
        with patch('steam.scan',return_value={'path':None,'steamid':None,'games':[],'accounts':[]}):app.sync()
        self.assertTrue(app.state['games'][0]['installed'])
    def test_time_can_clear_and_reject_nonfinite(self):
        app.handle('time',{'id':'1','value':'2.5'});self.assertEqual(app.state['completionTimes']['1'],2.5)
        app.handle('time',{'id':'1','value':''});self.assertNotIn('1',app.state['completionTimes'])
        for invalid in ['NaN','Infinity','-1']:
            with self.assertRaises(ValueError):app.handle('time',{'id':'1','value':invalid})
    def test_discord_cached_identity_not_connected(self):
        app.state['discord']={'username':'Example'};self.assertFalse(app.view_state()['connection']['discordConnected']);app.credentials['community']='secret';view=app.view_state();self.assertTrue(view['connection']['discordConnected']);self.assertNotIn('secret',json.dumps(view))
    def test_invalid_saved_state(self):
        app.STATE.write_text('{"games":null,"settings":{"spoilers":true},"ratings":[]}');s=app.load();self.assertEqual(s['games'],[]);self.assertEqual(s['ratings'],{});self.assertTrue(s['settings']['spoilers']);self.assertFalse(s['settings']['launchWithSteam'])
    def test_malformed_manifest(self):
        root=Path(self.tmp.name);(root/'steamapps').mkdir();(root/'steamapps/appmanifest_1.acf').write_text('"AppState" { "appid" "1" "name" "Game" "SizeOnDisk" "bad" "LastPlayed" "bad" }');self.assertEqual(steam.scan(root)['games'][0]['size'],0)
    def test_failed_account_switch_preserves_cache(self):
        app.state['onlineSteamId']=app.credentials['sid'];app.state['achievements']={'1':[{'unlocked':True}]}
        with patch('steam.scan',return_value={'path':None,'steamid':None,'games':[],'accounts':[]}),patch('steam.owned',side_effect=ValueError('Unavailable')):
            with self.assertRaises(ValueError):app.handle('credentials',{'sid':'76561198000000002','key':'b'*32})
        self.assertEqual(app.credentials['sid'],'76561198000000001');self.assertIn('1',app.state['achievements'])
    def test_startup_error_does_not_change_setting(self):
        with patch.object(app.os,'name','nt'),patch('app.startup',side_effect=OSError('error')):
            with self.assertRaises(OSError):app.handle('settings',{'launchWithSteam':True})
        self.assertFalse(app.state['settings']['launchWithSteam'])
if __name__=='__main__':unittest.main()
