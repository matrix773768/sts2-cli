"""No weights. Exercise the pinned state machine, masks, action selector and both continuation branches."""
from probe import *
from types import SimpleNamespace
import tempfile
def run(parent):
    read=verify(parent);m=machine(read)
    # Minimal deterministic adapter to test interfaces on toy inputs. No learned scores.
    m.GNUM=len(m.DOMAIN);m.SIZE=180+2*(m.K+1)+10+6+16
    tree=ast.parse(read('policy.py').read_text('utf-8-sig'))
    tree.body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ['rollout','terminal','decode','choose','makeX','maskof']]
    for n in tree.body:n.decorator_list=[]
    exec(compile(tree,'policy.py','exec'),m.__dict__)
    m.tensor=lambda x:x
    m.Batch.cat=np.zeros(200,dtype=int);m.Batch.vectors=np.zeros((200,7,64),dtype='f')
    class Result:
        def __init__(self,a):self.z=a
        def numpy(self):return self.z
        def detach(self):return self
    count=0
    for g in (5,6,7,8,18):
        rows=[];worlds=[]
        for r in (1,2,3):
            for j in range(4):
                w=[[5,2,0,1,4,1,0,0,0],[4,6,2,2,2,j%2,0,0,0],[2,1,0,2,4,0,1,2,0]]
                q=[g,r,-1,2,8,3,0,0,0];rows.append([q,w,reference(q,w)[1]])
                for c in w:
                    m.Batch.cat[(2*c[1]+c[8])*4+c[2]]=2*(c[1] if c[1]!=6 else c[2])
                    m.Batch.cat[64+(4 if c[7]==2 else c[7])*16+c[6]*2+c[5]]=int(c[5] and c[7]==0 and c[6]==0)
        for route in ['D','C']:
            class Net:
                def __init__(self):
                    self.route=route;self.a=m.K+(m.GNUM if route=='D' else 0);self.V=route=='D';self.m=7
                def __call__(self,x):
                    z=np.zeros((*x.shape[:2],self.a+130),'f')
                    for j,r in enumerate(x[0]):
                        plan=prefix(g)+[['max','min','sum'][r[21:24].argmax()],'return']
                        ix=m.OP[plan[r[-16:].argmax()]];z[:,j,ix]=1
                        if route=='D':z[:,j,m.K+m.GROUP[ix]]=1
                    return Result(z)
            for forced,flip in [(False,False),(True,False),(True,True)]:
                z=evaluate(m,Net(),rows,forced,flip)
                assert z['hit'].all() and not z['status'].any()
                assert z['ops'].shape==(7,12,128)
                assert (z['paid']==sum(x in m.OPS[:5] for x in prefix(g))*3).all()
                count+=z['hit'].size
    with tempfile.TemporaryDirectory() as d:
        f=Path(d)/'r.npz';save(f,z)
        with np.load(f) as data:assert all(np.array_equal(data[k],v) for k,v in z.items())
    print('OK',count,'scripted row-seed runs, no model inference')
if __name__=='__main__':run(Path(sys.argv[1]))
