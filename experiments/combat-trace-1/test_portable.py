"""Offline end-to-end tests. Requires only the two distributed folders."""
import copy,gzip,hashlib,json,re,unittest
from pathlib import Path
import reader
D=reader.DOC
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=reader.read(D/'TRACE.json.gz')
        cls.ds=cls.data['runs']
        cls.checks=reader.read(D/'CHECKS.json')
    def test_page_and_table(self):
        html=(D/'TRACE.html').read_text('utf8')
        self.assertEqual(digest(D/'TRACE.html'),self.checks['web']['sha256'])
        match=re.search(r'<script type="application/json" id="data">(.*)</script>',html)
        self.assertEqual(json.loads(match[1]),self.data)
        self.assertNotRegex(html,r'<(?:script|img|iframe)[^>]*\bsrc\s*=|<link\b')
        self.assertIn("default-src 'none'",html)
        self.assertEqual(hashlib.sha256(gzip.decompress((D/'observer.patch.gz').read_bytes())).hexdigest(),
            self.checks['versions']['build']['patch'])
    def test_full_ledger(self):
        for k,d in self.ds.items():
            r=reader.audit(d)[0]
            self.assertEqual(json.loads(json.dumps(r)),self.checks['records'][k]['ledger'])
            scores=next((v['values']for v in d['events']if v['type']=='score'),[])
            self.assertEqual(scores,self.checks['records'][k]['endpointValues'])
            self.assertEqual(d['retrospective'],self.checks['records'][k]['retrospective'])
    def test_specific_edges(self):
        for k,expected in [('AP',{34:103}),('BP',{0:7,16:76,2:19,35:139}),('BW48',{7:47}),('CP',{0:132,1:134})]:
            ids=reader.audit(self.ds[k])[0]['ids']
            for n,t in expected.items():self.assertEqual(ids[n],t)
        for k,budget in [('AP',192),('ARef',363),('BP',192),('BW48',48),('CP',192),('CW48',48),('DP',192)]:
            self.assertEqual(sum(v['type']=='step' for v in self.ds[k]['events']),budget)
        self.assertEqual(next(v['codes']for v in self.ds['DP']['events']if v['type']=='prices'),[5,0,6,1])
    def test_prefix_and_charges(self):
        for s,b in [('AP','ARef'),('BW48','BP'),('CW48','CP')]:
            d=self.ds[s];w=self.ds[b]
            def edges(c):return [(e['path'],c['states'][e['pre']])for e in c['events']if e['type']=='step']
            e=edges(d)
            self.assertEqual(e,edges(w)[:len(e)])
        for k in self.ds:
            d=self.ds[k]
            ss=[e for e in d['events']if e['type']=='step']
            tally=reader.Counter(d['actions'][d['states'][e['pre']]['menu'][e['code']]][0]for e in ss)
            if k=='AP':self.assertEqual(tally,{'card':116,'end':76})
            if k=='BP':self.assertEqual(tally,{'card':98,'end':45,'choice':49})
            if k=='CP':self.assertEqual(tally,{'card':100,'drink':22,'discard':6,'end':64})
            if k=='DP':self.assertEqual(tally,{'card':66,'drink':28,'discard':25,'end':73})
    def test_reject_corruption(self):
        for k,t,field,val in [('AP','step','at',4),('BP','pop','code',0),('CP','admit','id',1),('DP','prices','decision',5)]:
            d=copy.deepcopy(self.ds[k])
            e=next(a for a in d['events'] if a['type']==t)
            self.assertNotEqual(e[field],val)
            e[field]=val
            with self.assertRaises(AssertionError):reader.audit(d)
    def test_manifest(self):
        p=D/'MANIFEST.json'
        if not p.exists():self.skipTest('unsealed draft')
        self.assertEqual(digest(p),reader.read(D/'SEAL.json')['manifest'])
        for rel,item in reader.read(p).items():
            self.assertEqual(digest(D.parents[1]/rel),item['sha256'],rel)
if __name__=='__main__':unittest.main()
