import copy,json,struct,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import app,steam,automation,extensions

class LibraryTests(unittest.TestCase):
    def test_cached_uninstalled_games_and_review(self):
        def kv(k,v):return b'\x01'+k.encode()+b'\0'+v.encode()+b'\0'
        def obj(k,v):return b'\0'+k.encode()+b'\0'+v+b'\x08'
        def record(i,name,typ):
            content=obj('appinfo',obj('common',kv('name',name)+kv('type',typ)+kv('review_percentage','94')+kv('review_score','8')))+b'\x08'
            return struct.pack('<II',i,60+len(content))+bytes(60)+content
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);(root/'steamapps').mkdir();(root/'config').mkdir();(root/'config/loginusers.vdf').write_text('"users" { "76561197960265729" { "PersonaName" "Test" "mostrecent" "1" } }')
            for i in (620,400,900): (root/f'appcache/librarycache/{i}').mkdir(parents=True)
            (root/'appcache/appinfo.vdf').write_bytes(struct.pack('<II',0x07564428,1)+record(620,'Portal 2','Game')+record(400,'Portal','Game')+record(900,'Utility','Tool')+bytes(4))
            data=steam.scan(root);gs={g['id']:g for g in data['games']}
            self.assertEqual(set(gs),{'620','400'});self.assertFalse(gs['620']['installed']);self.assertEqual(gs['400']['cachedRating'],94)
    def test_hashed_appinfo_format(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);(root/'appcache').mkdir();names=['appinfo','common','name','type'];keys=lambda t,k:bytes([t])+struct.pack('<I',k)
            body=keys(0,0)+keys(0,1)+keys(1,2)+b'Example\0'+keys(1,3)+b'Game\0'+b'\x08\x08\x08'
            entry=struct.pack('<II',620,60+len(body))+bytes(60)+body+bytes(4);end=16+len(entry)
            (root/'appcache/appinfo.vdf').write_bytes(struct.pack('<IIQ',0x07564429,1,end)+entry+struct.pack('<I',len(names))+b'\0'.join(x.encode() for x in names)+b'\0')
            self.assertEqual(steam.local_library.appinfo(root,{'620'})['620']['name'],'Example')
    def test_hashed_cover_prefers_wide(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);p=root/'appcache/librarycache/620'/('a'*40);p.mkdir(parents=True);(p/'library_header.jpg').write_bytes(b'\xff\xd8\xffwide');(p.parent/'library_600x900.jpg').write_bytes(b'\xff\xd8\xffportrait')
            self.assertEqual(steam.cached_cover('620',root)[0],b'\xff\xd8\xffwide')
    def test_reviews_wrapper_no_key(self):
        from urllib.parse import urlsplit,parse_qs
        with patch('extensions.get',return_value=b'{"response":{"query_summary":{"total_positive":96,"total_negative":4}}}') as get:
            self.assertEqual(automation.reviews('620')['rating'],96);q=parse_qs(urlsplit(get.call_args.args[0]).query);self.assertNotIn('key',q);self.assertEqual(json.loads(q['input_json'][0])['purchase_type'],1)
    def test_missing_review_not_zero(self):
        with patch('extensions.get',return_value=b'{"response":{}}'):
            with self.assertRaises(ValueError):automation.reviews('620')
    def test_merge_preserves_cached_uninstalled(self):
        s=copy.deepcopy(app.DEFAULT);s['games']=[{'id':'620','name':'Game','installed':False,'cached':True}]
        with patch.object(app,'state',s),patch.object(app,'credentials',{'sid':'123'}),patch.object(app,'save'):
            app.merge_public([{'id':'400','name':'Game 2','installed':False}], '123');self.assertEqual({x['id'] for x in app.state['games']},{'620','400'})
    def test_metadata_does_not_erase_rating(self):
        s=copy.deepcopy(app.DEFAULT);s['metadata']={'620':{'rating':98}}
        with patch.object(app,'state',s),patch.object(app,'save'),patch('extensions.store',return_value={'headerImage':'https://example.com/header.jpg'}):
            self.assertEqual(app.handle('metadata',{'id':'620'})['rating'],98)
