import unittest, copy, json
from unittest.mock import patch
import app, automation, extensions

class V9Tests(unittest.TestCase):
    def test_reviews_fallback(self):
        with patch('extensions.get',side_effect=[OSError('unavailable'),b'{"query_summary":{"total_positive":81,"total_negative":19}}']) as get:
            self.assertEqual(automation.reviews('620')['rating'],81)
            self.assertIn('store.steampowered.com/appreviews/620',get.call_args.args[0])
    def test_rarity_matches_api_names(self):
        with patch('extensions.get',return_value=b'{"achievementpercentages":{"achievements":[{"name":"A","percent":0.7},{"name":"B","percent":101}]}}'):
            self.assertEqual(automation.global_rarity('620'),{'A':0.7})
    def test_free_dlc_only(self):
        with patch('extensions.store',side_effect=lambda a:{'type':'dlc' if a!='3' else 'game','free':a!='2','name':a}):
            self.assertEqual(extensions.free_dlc(['1','2','3']),[{'id':'1','name':'1'}])
    def test_playtime_updates(self):
        s=copy.deepcopy(app.DEFAULT);s['games']=[{'id':'1','name':'Game','minutes':20,'installed':True}]
        with patch.object(app,'state',s),patch.object(app,'credentials',{'sid':'123','key':'','community':''}),patch.object(app,'save'),patch('steam.scan',return_value={'path':'test','steamid':'123','games':[{'id':'1','name':'Game','minutes':40,'installed':True}]}):
            app.sync();self.assertEqual(s['games'][0]['minutes'],40)
    def test_account_switch_clears_personal_data(self):
        s=copy.deepcopy(app.DEFAULT);s.update(wishlist=['1'],ratings={'1':4},sessions=[{'app':'1'}],activeSession={'app':'1'},achievements={'1':[{'id':'a'}]})
        with patch.object(app,'state',s),patch.object(app,'credentials',{'sid':'123','key':'','community':''}),patch.object(app,'save'),patch('steam.scan',return_value={'path':'test','steamid':'456','games':[]}):
            app.sync();self.assertEqual(s['ratings'],{});self.assertEqual(s['wishlist'],[]);self.assertEqual(s['sessions'],[]);self.assertIsNone(s['activeSession'])
    def test_presence_defaults(self):
        self.assertTrue(app.DEFAULT['presenceConfig']['showGame']);self.assertTrue(app.PUBLIC_CONFIG['client_id'])
