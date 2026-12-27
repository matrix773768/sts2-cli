"""Original KERNEL-2 P/W settings on authorized native entry prefixes. FULL proof outside wall."""
from refs8 import *
from clocks8 import *
import os
def check_sources():
    import base as four
    z=read(four.K/'open.json')
    meta=read(four.K/'lock.json')['confirmation_lock']['code_and_weights']
    for p,h in z['weights'].items():assert hashfile(four.A/p)==h
    assert four.source(four.K2/'build/h2/source')==z['engine']
    for n,s in z['rules'].items():assert four.source(four.CORE/n/'src')==s
    assert hashfile(four.native())==meta['native']
    return dict(native=meta['native'],weights=z['weights'],engine=sha(raw(z['engine'])),rules=sha(raw(z['rules'])))
def trial():
    preflight()
    v=check_sources()
    save('verified-base.json',v)
    print('checked',len(v['weights']),stamp())
    boot=Pair()
    print('loaded',stamp(),len(boot.c.lab.proc_events))
    r=next(r for r in authorized()if r['part']=='build')
    x=actual([r])[r['entry']]
    b=boot.entry(x)
    print(sorted(b),b['hash']==x['hash'],stamp())
class Pair:
    def __init__(self):
        c,bb,cfg,binary=packages()
        self.c=c;self.cfg=cfg
        sources=read(Z/'contracts.json')
        assert sources['configs']==cfg and sources['bin']==binary and sources['build']==hashfile(c.U/'build.json')
        assert hashfile(L/'combat-optimal-4/run01/lock.json')==sources['lock']
        for name,h in sources['host'].items():assert hashfile(R/name)==h,name
        assert read(Z/'verified-base.json')['weights']
        c.K=c.DL=bb.K=Z
        path=Z/f'hosts/probe-{time.time_ns()}'
        c.prep(path,binary,dict(adapter='combat-solve-8',process=os.getpid()))
        c.boot(path,mask=0)
        pool=c.B/'map.gz'
        assert hashfile(pool)==read(c.B/'done.json')['donors']
        self.pool=read(pool);self.host=path;self.dev=access.load_dev()
        self.engine=c.lab.live.nv.LAB
        real=self.engine.run
        def measure(q,*args,**kw):
            if not q.get('por_entry'):return real(q,*args,**kw)
            assert self.end is None
            w,r=real(q,*args,**kw)
            self.end=stamp()
            return w,r
        self.engine.run=measure
    def entry(self,x):
        row=x['r']
        access.require_dev(self.dev,row['entry_key'],row['world_key'])
        a=self.pool[row['world_key']]
        b=self.c.bound(row,self.c.xp.getdata(a),a)
        assert b['prefix']==x['request']['prefix']and b['seed']==x['request']['seed']
        return b
    def fight(self,b,arm):
        cfg=self.cfg['PW'.index(arm)]
        self.end=None
        go=stamp()
        z=self.c.battle(b,cfg)
        stop=stamp()
        assert self.end is not None and z['verified']and z['verification']=='FULL'
        timings=duration(go,self.end)
        assert 0<z['wall']<=timings['wall']*1e-9+.0001
        w=z['world']
        assert w['por']['cap']==cfg['cap']and w['por']['counts'][0]==0
        assert w['status']in ['BattleVictory','Death']
        assert all(v['stats']['steps']<=cfg['cap']for v in w['search_log'])
        return dict(arm=arm,clock=timings,proof_wall=stop[0]-self.end[0],engine_wall=z['wall'],
                    steps=w['steps'],search=sum(v['stats']['steps']for v in w['search_log']),
                    tape=w['tape'],settled=w['settled'][0]['hp'],death=w['status']=='Death',
                    proof=sha(raw(z['proof'])),host=self.host.relative_to(Z).as_posix())
if __name__=='__main__':trial()
