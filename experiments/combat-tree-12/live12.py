"""One search executable. Public inputs select only the lossless state encoding.
An unsuccessful search/transition in either encoding is final for this entry."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from dev12 import *
from join12 import BUILD,b9
import os
def binary(tag):
    d=BUILD/tag
    p=read(d/'pin.json')
    assert p['exe']==digest(d/'tree9.exe') and p['model']==digest(b9.network())
    return d/'tree9.exe'
class Live(Trial):
    def __init__(self,tag):
        super().__init__()
        self.path=binary(tag)
        self.large=None
    def close(self):
        if self.large:
            self.large.stdin.close();self.large.wait()
        super().close()
    def wide(self,req,**kw):
        if self.large is None or self.large.poll()!=None:
            log=OUT/'stderr'/f'{time.time_ns()}.log'
            log.parent.mkdir(exist_ok=True)
            self.log=log
            with log.open('xb')as fp:
                self.large=subprocess.Popen([self.path],stdin=-1,stdout=-1,stderr=fp,
                    env=dict(os.environ,TREE9_MODEL=str(b9.network()),COMPACT_G1=str(ft.G1),RUST_BACKTRACE='1'))
        p=self.large
        p.stdin.write(orjson.dumps(dict(req,**kw))+b'\n');p.stdin.flush()
        r=p.stdout.readline()
        if not r:
            p.wait()
            raise RuntimeError(self.log.name+'\n'+self.log.read_text('utf8',errors='replace')[-1600:])
        return orjson.loads(r)
    def run(self,req,**kw):
        # The codec is determined before the first call to the solver and is
        # independent of scores, target cohorts, seed, room or expected welfare.
        st=time.perf_counter_ns()
        frame,=self.p(**req,init=True,history=True)
        bars,g=opening(frame,self.u)
        z=dict(foe=rules.math5.ids(frame['board']),tags=tags(frame,g),bars=bars,
               admission_ns=time.perf_counter_ns()-st)
        assert bool(bars)==(g is None)
        if g is not None:
            a=dict(codes=[],tape=[],quotes=[],law=[],paid=[],moves=[],turns=[],profile=[0]*3,off=0)
            start=time.perf_counter_ns()
            try:self.playout(frame,g,a)
            except (*rules.wide1.EXCEPTIONS,RuntimeError,BrokenPipeError,ZeroDivisionError) as ex:
                return dict(z,status='gap',failed=signature(ex),trace=traceback.format_exc()[-1800:],math=a)
            z['tree_ns']=time.perf_counter_ns()-start
            assert a['quotes'] and not a['off']
            u=dict(arm='M',backend='packed',math=a,tape=a['tape'],won=not a['death'],settled=a['settled'])
        else:
            try:u=self.wide(req,**kw)
            except RuntimeError as e:return dict(z,status='gap',failed='wide.panic',trace=str(e))
            if 'gap'in u:return dict(z,status='gap',failed=u['gap'])
            u.update(arm='H',backend='extended',settled=u['hp'])
        return dict(z,status='complete',result=u)
def test(tag,name):
    verify()
    dev=api.cohort('dev',192)
    cases=[('1Weak',0),('1Boss',47),('1Boss',150),('1Boss',164)]
    for cell in ['1Elite','1Boss']:
        cases.append((cell,next(j for c,j,_,bars,*_ in get('dev/scan192.gz')if c==cell and bars)))
    cases.extend((c,0)for c in CELLS[4:])
    with closing(Live(tag))as lab,closing(api.pv.Verify())as v:
        for cell,j in cases:
            r=api.pv.from_p2(v.probe,'dev',dev[cell][j])
            req=api.hdr(r['prefix'])
            stamp=time.perf_counter()
            z=lab.run(req,inspect=True,trace=True)
            save(f'dev/{name}/{cell}-{j}.gz',orjson.dumps(z))
            if z['status']!='complete':raise RuntimeError(z.get('trace',z.get('failed')))
            u=z['result']
            v.independent(r,u)
            if u['arm']=='M':
                y=get(f'dev/clean1/{cell}-{j}.gz')['math']
                assert u['math']['tape']==y['tape']
                stats=len(u['math']['quotes'])
            else:
                qs=[row['s'] for row in u['rows']if row['s']]
                stats=[len(qs),sum(q['work']['checks']for q in qs),sum(q['commits']for q in qs)]
            info(cell,j,z['foe'],u['arm'],u['settled'],stats,round(time.perf_counter()-stamp,2))
if __name__=='__main__':test(*sys.argv[1:])
