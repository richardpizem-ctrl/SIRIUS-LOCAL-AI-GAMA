import copy,json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
GAMA=ROOT
sys.path.insert(0,str(ROOT))
import sirius_knowledge_exchange as exchange

from sirius_pack_storage import PackManager

def tiny(language='sk', graph_id='sirius_beta'):
    return exchange.from_beta({'version':'5.x', 'entities':{
        'testovací pojem': {'number':3, 'nested':{'list':[False,None,1.25,'žltý']}, 'zdroj':'Testovací zdroj'},
        'výsledok':{}, 'ďalší výsledok':{}}, 'relations':[
        {'source':'testovací pojem','relation':'ma','target':'výsledok','source_url':'https://example.invalid/a','confidence':0.5},
        {'source':'testovací pojem','relation':'má','target':'ďalší výsledok','custom':{'a':[1,2]}}]},language,graph_id)

def semantic(data):
    return {'version':data['version'],'entities':data['entities'],
        'relations':sorted(data['relations'],key=lambda x:exchange.canonical(x))}

def snapshot(kg):
    return exchange.canonical({'entities':kg.entities,'relations':kg.relations})

class ContractTests(unittest.TestCase):

    def test_endpoint_text_preserves_case_units_and_punctuation(self):
        data = {'version': '5.x', 'entities': {'prúd': {}, '30 ma.': {}}, 'relations': [{'source': 'PRÚD', 'relation': 'má', 'target': '30 mA.'}]}
        p = exchange.from_beta(data, 'sk')
        self.assertEqual(exchange.to_beta(p), data)
        self.assertEqual(exchange.query(p, 'prúd', 'má')['results'][0]['answer'], '30 mA.')

    def test_exact_inverse_including_metadata_and_types(self):
        p = tiny()
        data = exchange.to_beta(p)
        self.assertEqual(exchange.from_beta(data, 'sk'), p)
        self.assertEqual(data['entities']['testovací pojem']['nested']['list'], [False, None, 1.25, 'žltý'])

    def test_order_independent_and_stable_after_addition(self):
        data = exchange.to_beta(tiny())
        p = exchange.from_beta(data, 'sk')
        data['entities'] = dict(reversed(list(data['entities'].items())))
        data['relations'].reverse()
        self.assertEqual(p, exchange.from_beta(data, 'sk'))
        data['entities']['nový pojem'] = {}
        extended = exchange.from_beta(data, 'sk')
        self.assertTrue(set(p['entities']) <= set(extended['entities']))

    def test_language_and_graph_identity_isolate_ids(self):
        (a, b, c) = (tiny(), tiny('en'), tiny(graph_id='other_graph'))
        self.assertFalse(set(a['entities']) & set(b['entities']))
        self.assertFalse(set(a['entities']) & set(c['entities']))

    def test_hash_collision_is_rejected(self):
        with patch.object(exchange, 'stable_id', return_value='123'):
            with self.assertRaises(exchange.ExchangeError):
                tiny()

    def test_exact_relation_labels_no_diacritic_loss(self):
        p = tiny()
        self.assertEqual(exchange.query(p, 'testovací pojem', 'ma')['results'][0]['answer'], 'výsledok')
        self.assertEqual(exchange.query(p, 'testovací pojem', 'má')['results'][0]['answer'], 'ďalší výsledok')

    def test_sources_missing_not_invented(self):
        p = tiny()
        data = exchange.to_beta(p)
        data['entities']['testovací pojem'].pop('zdroj')
        p = exchange.from_beta(data, 'sk')
        answer = exchange.query(p, 'testovací pojem', 'má')['results'][0]
        self.assertTrue(answer['source_missing'])
        self.assertIn('nie je uvedený', answer['source'])

    def test_tampering_and_structural_damage_rejected(self):
        cases = []
        for (field, value) in [('schema_version', 2), ('schema_version', True), ('language', 'xx'), ('graph_id', '../escape'), ('edges', {}), ('entities', []), ('extra', 1)]:
            p = tiny()
            p[field] = value
            p['checksum'] = exchange.checksum(p)
            cases.append(p)
        p = tiny()
        p['edges'][0]['target'] = '999'
        p['checksum'] = exchange.checksum(p)
        cases.append(p)
        p = tiny()
        p['edges'].append(copy.deepcopy(p['edges'][0]))
        p['checksum'] = exchange.checksum(p)
        cases.append(p)
        p = tiny()
        p['edges'][0]['metadata']['source'] = 'forged'
        p['checksum'] = exchange.checksum(p)
        cases.append(p)
        p = tiny()
        key = next(iter(p['entities']))
        p['entities'][key]['name'] = 'changed'
        p['checksum'] = exchange.checksum(p)
        cases.append(p)
        p = tiny()
        p['checksum'] = '0' * 64
        cases.append(p)
        for (i, p) in enumerate(cases):
            with self.subTest(case=i), self.assertRaises(exchange.ExchangeError):
                exchange.validate(p)

    def test_invalid_json_and_resource_limits(self):
        for raw in ['{"x":1,"x":2}', '{"x":NaN}', '{"x":Infinity}', b'\xff', '{"x":']:
            with self.subTest(raw=repr(raw)), self.assertRaises(exchange.ExchangeError):
                exchange.strict_json(raw)
        with patch.object(exchange, 'MAX_BYTES', 20):
            with self.assertRaises(exchange.ExchangeError):
                exchange.strict_json('"' + 'x' * 50 + '"')
        with patch.object(exchange, 'MAX_ENTITIES', 1):
            with self.assertRaises(exchange.ExchangeError):
                exchange.validate(tiny())
        deep = {}
        at = deep
        for _ in range(30):
            at['n'] = {}
            at = at['n']
        with self.assertRaises(exchange.ExchangeError):
            exchange.validate_json(deep)

    def test_query_unknown_and_ambiguous_never_guesses(self):
        data = {'version': '5.x', 'entities': {'sud': {}, 'súd': {}, 'odpoveď': {}}, 'relations': []}
        p = exchange.from_beta(data, 'sk')
        self.assertEqual(exchange.query(p, 'sud', 'je')['status'], 'not_found')
        data['entities'] = {'mýš': {}, 'myš': {}, 'odpoveď': {}}
        p = exchange.from_beta(data, 'sk')
        self.assertEqual(exchange.query(p, 'mys', 'je')['status'], 'ambiguous')

class StorageTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=ROOT)
        self.path=Path(self.temp.name)
        self.manager=PackManager(self.path)
        self.p=tiny()

    def tearDown(self):self.temp.cleanup()

    def install(self,p=None,**options):
        p=p or self.p
        return self.manager.import_exchange(p,approved=True,expected_checksum=p['checksum'],**options)

    def test_preview_has_no_storage_side_effect(self):
        self.assertEqual(self.manager.preview_exchange(self.p)['status'],'preview')
        self.assertEqual(list(self.path.iterdir()),[])

    def test_approval_and_content_binding(self):
        for approved,digest in [(False,self.p['checksum']),('YES',self.p['checksum']),(1,self.p['checksum']),(True,None),(True,'0'*64)]:
            with self.subTest(approved=approved,digest=digest):
                self.assertEqual(self.manager.import_exchange(self.p,approved=approved,expected_checksum=digest)['status'],'error')
        self.assertEqual(list(self.path.iterdir()),[])

    def test_persistent_roundtrip_and_restart(self):
        self.assertEqual(self.install()['status'],'imported')
        self.assertEqual(PackManager(self.path).export_exchange('sk'),self.p)
        self.assertEqual(self.manager.export_exchange('sk'),self.p)
        result=self.manager.query_knowledge('testovací pojem','ma')
        self.assertEqual(result['results'][0]['source'],'https://example.invalid/a')

    def test_modified_return_object_cannot_corrupt_cache(self):
        self.install();obj=self.manager.export_exchange('sk');obj['entities'].clear()
        pack=self.manager.load('sirius_exchange_sk');pack['entries'].clear()
        self.assertEqual(self.manager.export_exchange('sk'),self.p)

    def test_repeated_import_idempotent(self):
        self.install();path=self.path/'sirius_exchange_sk.json';before=path.read_bytes()
        self.assertEqual(self.install()['status'],'unchanged')
        self.assertEqual(path.read_bytes(),before)

    def test_stale_preview_and_other_graph_rejected(self):
        self.install();data=exchange.to_beta(self.p);data['entities']['new']={};new=exchange.from_beta(data,'sk')
        self.assertEqual(self.install(new)['status'],'error')
        self.assertEqual(self.install(tiny(graph_id='foreign'),expected_previous_checksum=self.p['checksum'])['status'],'error')
        self.assertEqual(self.manager.export_exchange('sk'),self.p)

    def test_update_and_explicit_restore_previous(self):
        self.install();data=exchange.to_beta(self.p);data['entities']['new']={};new=exchange.from_beta(data,'sk')
        self.assertEqual(self.install(new,expected_previous_checksum=self.p['checksum'])['status'],'imported')
        self.assertEqual(self.manager.restore_previous('sk',approved=False)['status'],'error')
        restored=self.manager.restore_previous('sk',approved=True,expected_checksum=self.p['checksum'],expected_previous_checksum=new['checksum'])
        self.assertEqual(restored['status'],'imported')
        self.assertEqual(PackManager(self.path).export_exchange('sk'),self.p)

    def test_failed_write_preserves_old_disk_and_cache(self):
        self.install();before=(self.path/'sirius_exchange_sk.json').read_bytes()
        data=exchange.to_beta(self.p);data['entities']['new']={};new=exchange.from_beta(data,'sk')
        import sirius_pack_storage
        original=os.replace
        def fail_active(src,dst):
            if Path(dst).suffix=='.json':raise OSError('simulated interruption before commit')
            return original(src,dst)
        with patch.object(sirius_pack_storage.os,'replace',side_effect=fail_active):
            self.assertEqual(self.install(new,expected_previous_checksum=self.p['checksum'])['status'],'error')
        self.assertEqual((self.path/'sirius_exchange_sk.json').read_bytes(),before)
        self.assertEqual(self.manager.export_exchange('sk'),self.p)
        self.assertFalse(list(self.path.glob('*.tmp')))

    def test_bad_input_never_replaces_valid_file(self):
        self.install();before=(self.path/'sirius_exchange_sk.json').read_bytes()
        bad=copy.deepcopy(self.p);bad['checksum']='0'*64
        self.assertEqual(self.install(bad,expected_previous_checksum=self.p['checksum'])['status'],'error')
        self.assertEqual((self.path/'sirius_exchange_sk.json').read_bytes(),before)

    def test_sk_and_en_isolated(self):
        self.install();en=tiny('en');self.install(en)
        self.assertEqual(self.manager.export_exchange('sk'),self.p)
        self.assertEqual(self.manager.export_exchange('en'),en)

    def test_concurrent_same_payload_is_safe(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            results=list(pool.map(lambda _:self.install(),range(8)))
        self.assertEqual(sum(r['status']=='imported' for r in results),1)
        self.assertTrue(all(r['status'] in ('imported','unchanged') for r in results))
        self.assertEqual(self.manager.export_exchange('sk'),self.p)

    def test_traversal_and_checksum(self):
        (self.path/'valid.json').write_text(json.dumps({'name':'test','version':'1','entries':{},'checksum':'0'*64}),encoding='utf-8')
        self.assertIsNone(self.manager.load('valid'))
        for name in ['../outside','..\\outside',str(self.path/'outside'),'a/b','a:b',None,[]]:
            with self.subTest(name=name):self.assertIsNone(self.manager.load(name))

    def test_malformed_exchange_wrapper_and_huge_priority_do_not_crash(self):
        for i,data in enumerate([{'name':'bad','version':'1','pack_type':exchange.FORMAT,'entries':{}},
                                 {'name':'bad','version':'1','entries':{},'priority':10**500}]):
            (self.path/(str(i)+'.json')).write_text(json.dumps(data),encoding='utf-8')
            self.assertIsNone(self.manager.load(str(i)))

    def test_process_restart_imported_data(self):
        self.install()
        code="import sys,json;from sirius_pack_storage import PackManager;m=PackManager(sys.argv[1]);print(json.dumps(m.export_exchange('sk'),ensure_ascii=True))"
        proc=subprocess.run([sys.executable,'-B','-c',code,str(self.path)],cwd=GAMA,capture_output=True,text=True,encoding='utf-8',timeout=30)
        self.assertEqual(proc.returncode,0,proc.stderr)
        self.assertEqual(json.loads(proc.stdout),self.p)

if __name__=="__main__":unittest.main()
