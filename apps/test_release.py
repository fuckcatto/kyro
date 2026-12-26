import copy, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import app, auth_broker as auth
class ReleaseTests(unittest.TestCase):
    def test_cancel_pair_requires_key(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(auth,'DB',str(Path(tmp)/'auth.db')):
            p=auth.begin(); auth.cancel(p['pair'],'wrong'); self.assertEqual(auth.poll(p['pair'],p['key'])['status'],'pending');auth.cancel(p['pair'],p['key']);self.assertEqual(auth.poll(p['pair'],p['key'])['status'],'expired')
    def test_public_origin_validation(self):
        with patch.dict(app.os.environ,{'FORMLINE_FREE_AUTH_ORIGIN':'https://example.test/'}):self.assertEqual(app.auth_origin(),'https://example.test')
        for invalid in ('http://example.test','https://example.test/foo','https://a:b@example.test','https://example.test?x=1'):
            with patch.dict(app.os.environ,{'FORMLINE_FREE_AUTH_ORIGIN':invalid}):self.assertEqual(app.auth_origin(),'')
    def test_game_launch_does_not_accept_unknown_id(self):
        with patch.object(app,'state',copy.deepcopy(app.DEFAULT)):
            with self.assertRaises(ValueError):app.handle('launch-game',{'id':'123'})
    def test_no_customer_role_for_free_session(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(auth,'DB',str(Path(tmp)/'auth.db')):
            p=auth.begin()
            with auth.db() as c:c.execute('UPDATE pairs SET status=?,user=? WHERE pair=?',('connected','{"id":"1","username":"Test"}',p['pair']))
            result=auth.poll(p['pair'],p['key']);self.assertEqual(result['status'],'connected');self.assertTrue(result['session'])
