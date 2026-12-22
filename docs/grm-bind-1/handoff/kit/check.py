"""Run from the unpacked directory. No dependencies unless a source path is given."""
from pathlib import Path
import hashlib, json, sys, unittest
from binding import fit,canon,OPS,signature
HERE=Path(__file__).resolve().parent
def verify():
    base=HERE.parent
    found=set()
    for line in (base/'SHA256SUMS').read_text().splitlines():
        digest,name=line.split('  ',1)
        p=(base/name).resolve()
        if not p.is_relative_to(base) or name in found or hashlib.sha256(p.read_bytes()).hexdigest()!=digest: raise ValueError(name)
        found.add(name)
    print('checked',len(found),'files')

def q(g,r):
    return (g,r,-1,1,3,1,0,0,0)

def paired(rows_a,rows_b):
    """Groups indexed by (parent_world,seed); exact bool or None per side.
    Order: changed A/B then stable A/B. None denotes a technical issue ONLY.
    """
    if not rows_a or rows_a.keys()!=rows_b.keys():raise ValueError('unpaired')
    def bounds(row):
        if len(row)!=4 or any(v is not None and type(v)!=bool for v in row):raise ValueError('invalid row')
        return int(all(v is True for v in row)),int(not any(v is False for v in row))
    cells=[0,0,0,0];unresolved=0;lo=hi=0
    for key in rows_a:
        a,A=bounds(rows_a[key]); b,B=bounds(rows_b[key])
        lo+=b-A; hi+=B-a
        if None in rows_a[key] or None in rows_b[key]: unresolved+=1
        else:cells[2*a+b]+=1
    return dict(n=len(rows_a),both_wrong=cells[0],gain=cells[1],loss=cells[2],both_right=cells[3],
                technical=unresolved,delta_lower=lo/len(rows_a),delta_upper=hi/len(rows_a))

class Tests(unittest.TestCase):
    def setUp(self):
        self.rows=[(q(g,r),(g,9+r,46)) for g in range(4) for r in range(1,4) if (g,r)!=(2,1)]
    def test_simple(self):
        for m in ('B0','BF','BC','BS'):
            self.assertEqual(fit(self.rows,m).predict(q(2,1))[0],(2,10,46))
    def test_miss(self):
        self.assertEqual(fit(self.rows,'T').predict(q(2,1))[1],'nearest')
    def test_canon(self):
        self.assertEqual(canon([1,0,17]),(0,1,17))
        self.assertEqual(canon([1,0,18]),(1,0,18))
    def test_fields(self):
        a=list(q(1,3));a[3:6]=[9,9,9];a[8]=7
        self.assertEqual(signature(a),signature(q(1,3)))
    def test_failure(self):
        self.assertEqual(fit(self.rows,'B0').predict(q(100,1)),((),'unknown'))
    def test_compare(self):
        x=[True]*4;y=x[:3]+[False]
        d=paired({1:x,2:y,3:y,4:x},{1:y,2:x,3:y,4:x})
        self.assertEqual([d[k] for k in ('both_right','gain','loss','both_wrong')],[1]*4)
    def test_missing(self):
        v=paired({1:[True]*4},{1:[True]*3+[None]})
        self.assertEqual((v['delta_lower'],v['delta_upper']),(-1.,0.))
        with self.assertRaises(ValueError):paired({1:[False]*4},{2:[True]*4})
    def test_unknown_known_false(self):
        v=paired({1:[True]*4},{1:[None,False,True,True]})
        self.assertEqual(v['delta_upper'],-1)
    def test_schema(self):
        with self.assertRaises(ValueError):paired({1:[True]*3},{1:[True]*4})
    def test_pilot(self):
        rows=json.loads((HERE/'pilot.json').read_text())
        self.assertEqual(len(rows),55)
        for row in rows:
            self.assertEqual(row['n'],sum(row['sources'].values()))
            self.assertLessEqual(row['correct']+row['invalid'],row['n'])

if __name__=='__main__':
    verify()
    if not unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests)).wasSuccessful():sys.exit(1)
    if len(sys.argv)>1:
        import pilot
        if pilot.run(Path(sys.argv[1]))!=json.loads((HERE/'pilot.json').read_text()):raise ValueError('pilot drift')
        print('pilot replay OK')
