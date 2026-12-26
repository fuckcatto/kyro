import unittest,json
from types import SimpleNamespace
from unittest.mock import patch
import automation
class AutomationTests(unittest.TestCase):
    def test_public_library(self):
        with patch('extensions.get',return_value=b'<gamesList><games><game><appID>620</appID><name>Portal 2</name><hoursOnRecord>1,234.5</hoursOnRecord></game></games></gamesList>'):
            self.assertEqual(automation.public_library('76561197960265729')[0]['minutes'],74070)
    def test_private_not_empty(self):
        with patch('extensions.get',return_value=b'<gamesList><error>Private</error></gamesList>'):
            with self.assertRaises(ValueError):automation.public_library('76561197960265729')
    def test_reviews(self):
        with patch('extensions.get',return_value=json.dumps({'query_summary':{'total_positive':90,'total_negative':10}}).encode()):
            self.assertEqual(automation.reviews('620')['rating'],90)
    def test_exact_title_and_app_id(self):
        e=SimpleNamespace(game_name='Portal 2',json_content={'profile_steam':620},main_story=8,main_extra=12,completionist=21)
        self.assertEqual(automation.match_times([e],'620','Portal 2')['completionist'],21)
        self.assertEqual(automation.match_times([e],'621','Portal 2'),{})
    def test_ambiguous_title(self):
        e=SimpleNamespace(game_name='Portal 2',json_content={},main_story=8,main_extra=None,completionist=21)
        self.assertEqual(automation.match_times([e,e],'620','Portal 2'),{})
