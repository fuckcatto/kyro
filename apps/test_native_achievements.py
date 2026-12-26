import copy, unittest, tempfile
from pathlib import Path
from unittest.mock import patch
import native_achievements as native
import app

class FakeClient:
    def __init__(self,rejected=(),unconfirmed=()):
        self.rows=[{'id':'a','name':'A','unlocked':False},{'id':'b','name':'B','unlocked':True},{'id':'c','name':'C','unlocked':False}]
        self.rejected=set(rejected);self.unconfirmed=set(unconfirmed);self.refresh_count=0;self.store_count=0;self.pending={}
    def refresh(self):self.refresh_count+=1
    def list(self):return copy.deepcopy(self.rows)
    def set(self,ident,target):
        if ident in self.rejected:return False
        self.pending[ident]=target;return True
    def store(self):
        self.store_count+=1
        for row in self.rows:
            if row['id'] in self.pending and row['id'] not in self.unconfirmed:row['unlocked']=self.pending[row['id']]

class NativeTests(unittest.TestCase):
    def test_read_never_writes(self):
        c=FakeClient();r=native.operate(c,'read');self.assertEqual(len(r['achievements']),3);self.assertEqual(c.store_count,0)
    def test_all_unlock_verified(self):
        c=FakeClient();r=native.operate(c,'write',None,True);self.assertEqual(r['confirmed'],3);self.assertTrue(all(x['unlocked'] for x in r['achievements']));self.assertEqual(c.refresh_count,2)
    def test_lock_one(self):
        c=FakeClient();r=native.operate(c,'write',['b'],False);self.assertEqual(r['confirmed'],1);self.assertFalse(any(x['unlocked'] for x in r['achievements']))
    def test_lock_all(self):
        c=FakeClient();r=native.operate(c,'write',None,False);self.assertEqual(r['confirmed'],3);self.assertFalse(any(x['unlocked'] for x in r['achievements']))
    def test_refusals_and_readback(self):
        c=FakeClient(rejected=['a'],unconfirmed=['c']);r=native.operate(c,'write',['a','c'],True);self.assertEqual(r['confirmed'],0);self.assertEqual(set(r['failed']),{'a','c'});self.assertFalse(all(x['unlocked'] for x in r['achievements']))
    def test_deduplication(self):
        c=FakeClient();r=native.operate(c,'write',['a','a'],True);self.assertEqual(r['requested'],1)
    def test_invalid_selection_no_write(self):
        c=FakeClient();
        with self.assertRaises(ValueError):native.operate(c,'write',['a','unknown'],True)
        self.assertEqual(c.pending,{})
    def test_save_error_not_reported_success(self):
        c=FakeClient();
        with patch.object(c,'store',side_effect=ValueError('Not confirmed')):
            with self.assertRaises(ValueError):native.operate(c,'write',['a'],True)
    def test_api_no_key_required(self):
        st=copy.deepcopy(app.DEFAULT);st['games']=[{'id':'123','name':'Test'}]
        rows=FakeClient().list()
        with patch.object(app,'state',st),patch.object(app,'credentials',{'key':'','sid':'76561198000000001'}),patch.object(app.steam,'root',return_value=Path('/test')),patch.object(native,'invoke',return_value={'achievements':rows}) as fn,patch.object(app,'save'):
            self.assertEqual(app.achievement_request('achievements',{'id':'123'}),rows);fn.assert_called_once();self.assertEqual(st['achievements']['123'][0]['id'],'a')
    def test_api_requires_confirmation(self):
        st=copy.deepcopy(app.DEFAULT);st['games']=[{'id':'123','name':'Test'}]
        with patch.object(app,'state',st),patch.object(app,'credentials',{'sid':'76561198000000001'}),patch.object(app.steam,'root',return_value=Path('/test')),patch.object(native,'invoke') as fn:
            with self.assertRaises(ValueError):app.achievement_request('achievement-write',{'id':'123','target':True})
            fn.assert_not_called()
    def test_api_unknown_game(self):
        with patch.object(app,'state',copy.deepcopy(app.DEFAULT)),patch.object(native,'invoke') as fn:
            with self.assertRaises(ValueError):app.achievement_request('achievements',{'id':'456'})
            fn.assert_not_called()
