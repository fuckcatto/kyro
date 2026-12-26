import copy, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import app

class DesktopReleaseTests(unittest.TestCase):
    def test_join_discord_is_fixed_invite(self):
        with patch('app.webbrowser.open',return_value=True) as launch:
            self.assertEqual(app.handle('join-discord',{'url':'https://example.com'}),{'ok':True})
            launch.assert_called_once_with('https://discord.gg/sXUpCHF6zW')

    def test_no_auth_or_presence_endpoints(self):
        with patch('app.webbrowser.open') as launch:
            for action in ('discord-begin','discord-poll','discord-disconnect','presence-config','community-publish','share-create'):
                with self.assertRaisesRegex(ValueError,'Unknown action'):app.handle(action,{})
            launch.assert_not_called()

    def test_legacy_login_data_removed(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(app,'STATE',Path(tmp)/'state.json'):
            app.STATE.write_text('{"discord":{"username":"Old"},"presenceConfig":{"showGame":true},"shareLinks":[{}],"settings":{"presence":true,"spoilers":true}}')
            loaded=app.load()
            for key in ('discord','presenceConfig','shareLinks'):self.assertNotIn(key,loaded)
            self.assertNotIn('presence',loaded['settings'])
            self.assertTrue(loaded['settings']['spoilers'])

    def test_game_launch_does_not_accept_unknown_id(self):
        with patch.object(app,'state',copy.deepcopy(app.DEFAULT)):
            with self.assertRaises(ValueError):app.handle('launch-game',{'id':'123'})
