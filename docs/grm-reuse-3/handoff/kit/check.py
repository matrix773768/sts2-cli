from pathlib import Path
from hashlib import sha256
import unittest, tempfile, csv, numpy as np
root=Path(__file__).resolve().parents[1]
if __name__=='__main__':
    for line in (root/'SHA256SUMS').read_text(encoding='utf8').splitlines():
        digest,name=line.split('  ',1)
        p=(root/name).resolve()
        if not p.is_relative_to(root) or sha256(p.read_bytes()).hexdigest()!=digest:
            raise ValueError('checksum error '+name)
    print('Manifest OK',flush=True)
import score
import probes as q

def scalar(row,x):
    def op(a,b,k):
        return (a+b,a*b,min(a,b),max(0,a-b),max(0,b-a))[k]
    f,a,b,c,d,i,j,h,t=map(int,row)
    a,b,c,d=[int(x[v]) for v in (a,b,c,d)]
    if f==4:return a//(b+1)+c
    z=op(a,b,i)
    if f==0:return z
    if f==1:return op(op(z,c,j),d,h)
    if f==2:return z if d>=t else c+t
    if f==3:return op(z,op(c,d,j),h)
    raise ValueError

class Checks(unittest.TestCase):
    def setUp(self):
        self.r=np.random.default_rng(177)
    def test_scalar(self):
        for family in range(5):
            f=q.draw(self.r,50,family)
            x=self.r.integers(0,10,(len(f),40,8))
            a=q.evaluate(f,x)
            b=[[scalar(row,t) for t in xx] for row,xx in zip(f,x)]
            np.testing.assert_array_equal(a,b)
    def test_interventions(self):
        for family in range(5):
            f=q.draw(self.r,16,family)
            (x,ids,new),ys=q.interventions(self.r,f)
            for n,entry in enumerate(f):
                for m,bg in enumerate(x[n]):
                    i,j=ids[n,m]
                    self.assertNotEqual(i,j)
                    self.assertTrue(np.all(bg[[i,j]]!=new[n,m]))
                    v=[]
                    for ix,jx in ((0,0),(1,0),(0,1),(1,1)):
                        t=bg.copy()
                        if ix:t[i]=new[n,m,0]
                        if jx:t[j]=new[n,m,1]
                        v.append(scalar(entry,t))
                    a,b,c,d=v
                    self.assertEqual(ys[n,m].tolist(),v+[b-a,c-a,d-c-b+a])
    def test_controls(self):
        for mode in ('R','I','M'):
            x,p,h=q.observations(self.r,40,mode)
            i,j=np.where(p>=0)
            self.assertTrue((p[i,j]<j).all())
            self.assertEqual(len(i)==0,mode=='R')
            changed=x[i,j]!=x[i,p[i,j]]
            self.assertTrue((changed.sum(1)==1).all())
            self.assertTrue(changed[np.arange(len(i)),h[i,j]].all())
    def test_prefix(self):
        for m in q.PREFIX:
            x,p,h=q.observations(self.r,16,'I',m)
            self.assertEqual(x.shape,(16,m,8))
            self.assertTrue((p<np.arange(m)).all())
    def test_compare(self):
        f=np.array([[1,0,1,2,3,1,0,0,1]])
        x=np.array([[[2,3,5,0,1,2,3,4],[4,3,5,0,9,9,9,9],[4,3,7,0,2,2,2,2]]])
        v=q.compare(f,x,q.evaluate(f,x),[[0,0]],[[1,2]],[[0,0]])
        self.assertEqual([a.tolist()[0] for a in v],[[True,True],[0,2],[0,2],[6,6],[-6,-6]])
    def test_relabel(self):
        p=self.r.permutation(8)
        f=q.draw(self.r,32,2)
        g=f.copy()
        g[:,1:5]=np.argsort(p)[f[:,1:5]]
        x=self.r.integers(0,10,(32,24,8))
        np.testing.assert_array_equal(q.evaluate(f,x)[:,::-1],q.evaluate(g,x[:,::-1,p]))
    def panel(self,change=None):
        with tempfile.TemporaryDirectory() as folder:
            z=Path(folder)
            rows=[[e,l,l] for e in ('a','b') for l in 'IMVU']
            scores=[[e,l,s,a,int(a=='G')] for e,l,_ in rows for s in score.SEEDS[:2] for a in 'EDFG']
            if change:change(scores)
            for filename,head,data in [('r','env,case,layer',rows),('s','env,case,seed,arm,status',scores)]:
                with (z/filename).open('w',newline='',encoding='utf8') as out:
                    w=csv.writer(out)
                    w.writerow(head.split(','))
                    w.writerows(data)
            return score.summarize(score.collect(z/'r',z/'s',(2,1,2)),2,200)
    def test_ok(self):
        s=self.panel()
        self.assertTrue(s['numeric_gates_pass'])
        self.assertEqual(s['comparisons']['primary']['gained'],8)
    def test_cluster(self):
        def change(t):
            for v in t:
                if v[0]=='b' and v[3] in ('G','D'):v[4]=int(v[3]=='D')
        z=self.panel(change)['comparisons']['primary']
        self.assertEqual(z['lower_bound_ci95_pp'],[-100,100])
        self.assertEqual(z['estimate_pp'],0)
    def test_uncertain(self):
        def change(t):
            for v in t:
                if v[1]=='V':v[4]='U'
        z=self.panel(change)['comparisons']['primary']
        self.assertEqual(z['bounds_pp'],[0,100])
        self.assertFalse(z['pass'])
    def test_guard(self):
        def change(t):
            for v in t:
                if v[1]=='I':v[4]=int(v[3]=='E')
        self.assertFalse(self.panel(change)['numeric_gates_pass'])
    def test_bad(self):
        for fn in (lambda t:t.pop(),lambda t:t.append(t[0]),lambda t:t[0].__setitem__(2,'other')):
            self.assertRaises(ValueError,self.panel,fn)
    def test_order(self):
        self.assertEqual(self.panel(),self.panel(lambda t:t.reverse()))

if __name__=="__main__":unittest.main(verbosity=2)
