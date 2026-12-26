import unittest, copy, tempfile, json, os, sys, threading, subprocess
from pathlib import Path
from unittest.mock import patch
from urllib.request import Request,urlopen
from urllib.error import HTTPError
import app, desktop

class PortableTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base=Path(tmp.name)
        for key,value in [('STATE',self.base/'state.json'),('state',copy.deepcopy(app.DEFAULT)),('credentials',dict(sid='123',community='',key=''))]:
            p=patch.object(app,key,value);p.start();self.addCleanup(p.stop)

    def test_wrong_account(self):
        app.state['games']=[{'id':'10','name':'Game'}]
        with patch('steam.root',return_value=self.base),patch('native_achievements.invoke') as invoke:
            with self.assertRaisesRegex(ValueError,'account changed'):
                app.achievement_request('achievement-write',dict(id='10',ids=['id'],target=True,confirmed=True,account='previous'))
            invoke.assert_not_called()

    def test_empty_public_result_preserves_owned(self):
        app.state['games']=[{'id':'10','name':'Game','owned':True}]
        app.merge_public([], '123')
        self.assertEqual(len(app.state['games']),1)
        self.assertEqual(app.state['publicSync'],'limited')

    def test_damaged_cache(self):
        app.STATE.write_text('{bad')
        self.assertEqual(app.load()['games'],[])
        self.assertEqual(next(self.base.glob('state-invalid-*')).read_text(),'{bad')

    def test_priorities_replace_offscreen_games(self):
        app.state['games']=[{'id':'10','name':'A'},{'id':'20','name':'B'}]
        with patch.object(app,'priorities',[]):
            app.handle('visible-games',{'ids':['10']})
            app.handle('visible-games',{'ids':['20','999']})
            self.assertEqual(app.priorities,['20'])
            app.handle('prioritize',{'id':'10'})
            self.assertEqual(app.priorities,['10'])

    def test_removed_actions_unavailable(self):
        for action in ('plugin','plugin-remove','free-dlc','grid-key','art-search','art-apply'):
            with self.assertRaisesRegex(ValueError,'Unknown action'):
                app.handle(action,{})

    def test_state_requests(self):
        server=app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        self.addCleanup(server.server_close); self.addCleanup(server.shutdown)
        url=f'http://127.0.0.1:{server.server_port}/api/state'
        with self.assertRaises(HTTPError) as status:urlopen(Request(url,b'{}'),timeout=2)
        self.assertEqual(status.exception.code,403)
        with urlopen(Request(url,b'{}',{'X-Formline-Session':app.token}),timeout=2) as r:
            data=json.load(r)
            self.assertIn('components',data)
            self.assertNotIn('accountProfiles',data)
            self.assertNotIn('sessions',data)
            self.assertNotIn('plugins',data)
        with urlopen(f'http://127.0.0.1:{server.server_port}/kyro-logo.webp',timeout=2) as r:
            self.assertEqual(r.headers['Content-Type'],'image/webp')
            self.assertEqual(r.read(),(app.ROOT/'kyro-logo.webp').read_bytes())
