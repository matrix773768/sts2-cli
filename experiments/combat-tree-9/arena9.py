"""Trusted FULL runner. The three E58 levels only differ in expansion limits.
Original v30 and old native comparisons cannot call the new backend.
"""
from lab9 import *
import math8
import verifyfight8 as proof
from verifyfight8 import stamp,duration,hdr
import restore1,pair1
from make8 import binary as former
from take9 import registry
# Direct only these disposable bridge directories to TREE9. Frozen binaries
# and historical module/data files remain untouched.
proof.ac.OUT=proof.h.OUT=OUT
def oldconfig():
    return old.get('freeze.json')['cells']['1Weak']['config']['U']
class Native(Tree):
    def __init__(self):
        self.tag='dune1';self.exe=former(self.tag)
        self.log=OUT/'stderr'/f'u{time.time_ns()}.log'
        self.log.parent.mkdir(exist_ok=True)
        with self.log.open('xb')as fp:
            self.p=subprocess.Popen([self.exe],stdin=-1,stdout=-1,stderr=fp,
                env=dict(os.environ,T8_HORIZON_MODEL=str(network()),RUST_MIN_STACK='16777216'))
def intake(v,z,group='fixed'):
    b=proof.slim(z['world'],z['j'])
    f,=v.probe(**hdr(b),init=True)
    assert f['enc'][:2]==[b['enc'],b['room']] and f['board']['hp']==b['entry'] and f['deck']==b['public']['deck']
    return dict(prefix=b,frame=f,public=proof.g.sha(proof.g.raw(f)),donor=sha(z['master'].encode())[:16],new_origin=group)
def development(v,p):
    i,j=p
    return intake(v,dict(old.get(f'p2/dev/{i:04}.gz'),j=j),'dev')
def config():
    return dict(P=None,U=oldconfig(),E=dict(depth=7,fuel=58000),S=dict(depth=1,fuel=58000),D=dict(depth=0,fuel=58000),G=dict(limb=58))
class Arena:
    def __init__(self,tag,arms):
        self.ctx=ExitStack()
        self.v=self.ctx.enter_context(closing(proof.Verify()))
        self.u=self.ctx.enter_context(closing(Native()))
        self.g=self.ctx.enter_context(closing(math8.E58()))
        self.h=self.ctx.enter_context(closing(Tree(tag)))
        self.arms=arms
    def close(self):self.ctx.close()
    def run(self,r,a):
        if a=='P':return self.v.original(r)
        req=hdr(r['prefix']);cfg=self.arms[a]
        t0=stamp()
        if a=='G':
            if proof.h.protected(r):return dict(gap='old-unsupported')
            z=self.g.quote(req)
            if z.get('pass_to_native'):return dict(gap='old-domain',bars=z['pass_to_native'])
            if z.get('error') or z['off']:return dict(gap='old-validation',math=z)
            x=dict(tape=z['tape'],math=z,won=not z['death'],hp=z['settled'],paid=sum(z['paid']))
        elif a=='U':x=self.u.ask(**req,cfg=cfg)
        else:
            assert a in ('E','D','S')
            x=self.h.ask(**req,**cfg)
        t=duration(t0,stamp())
        x.update(whole=t['wall'],cpu=t['cpu'],arm=a)
        if 'gap' not in x:
            if a!='G':
                assert x['entry']['act']==r['prefix']['act'] and x['entry']['enc'][:2]==[r['prefix']['enc'],r['prefix']['room']]
                x['tape']=[q['a'] for q in x['rows']]
            x['settled']=x['hp'];self.v.independent(r,x)
            assert x['settled']>=0 and x['won']==(x['settled']>0) and x['projection'] and x['proof']
        return x
    def warm(self):
        r=development(self.v,[0,0])
        for a in ('P','U','E','D','S','G'):
            v=self.run(r,a);assert 'gap' not in v,(a,v.get('gap'))
def test(tag,name,n):
    arms=config()
    with closing(Arena(tag,arms)) as h:
        for r in sorted(get('dev/survey.json')['rows'],key=lambda v:v['j']):
            if r['j']>=n:continue
            k=f"dev/{name}/{r['cell']}-{r['j']}.gz"
            if (OUT/k).exists():continue
            b=development(h.v,r['pos'])
            z={}
            for a in 'EPUDS'+('G' if r['cell'] in CELLS[:2] else ''):
                x=h.run(b,a);z[a]=x
                if a=='E' and 'gap' not in x:info('E58',stats(x))
                if a in ('D','S') and 'gap' not in z['E'] and 'gap' not in x:
                    assert [(p[0],p[1]) for p in x['rows'][0]['s']['prices']]==[(p[0],p[1])for p in z['E']['rows'][0]['s']['prices']]
            info(r['cell'],r['j'],[(a,v.get('gap')or v['settled'],round(v.get('whole',0)/1e6))for a,v in z.items()])
            save(k,orjson.dumps(z))
if __name__=='__main__':test(*sys.argv[1:3],int(sys.argv[3]))
