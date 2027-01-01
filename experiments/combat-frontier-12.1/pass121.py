"""Contemporaneous evidence only. Fixed-tail transmission is a diagnostic."""
from mount121 import rt
from lab121 import *
import evidence12 as ev
import net12 as net
import torch,numpy as np
from fixed11 import same
MODES='B E H T0 T1 L meta'.split()
def combine(v,h,u,l,r,base,settle,process,shock=0.):
    delta=process-h+shock
    return [v,settle,v+delta,h+u,h+delta+u,base-l+r+u]
class Propagate(rt.Revised):
    def __init__(self,m,route='H',extra=False):
        self.route=route;self.extra=extra
        self.meta=np.asarray(read(F/'evidence/beta.json')['modes']['metadata_residual'])
        super().__init__(m)
    def reset(self):
        super().reset();self.paths={};self.seen=[]
    @torch.inference_mode()
    def prices(self,bs,deck,depth):
        if depth!=1:return net.Quotes.prices(self,bs,deck,depth)
        n=len(self.history)
        vs=super().prices(bs,deck,depth)
        states={rt.hashboard(b):b for b in bs if not b['terminal']}
        added=self.history[n:]
        if added:
            passkey={r['sim']['key']for r in added if r['sim']}
            if len(passkey)>1:raise ValueError('later evidence')
            boards=[states[r['state']]for r in added]
            if self.extra:
                z=net.run(self.m,boards,net.static(deck))['z'][:,0].numpy()
            for i,r in enumerate(added):
                v,h=r['before'];end,near=r['after'];b=boards[i]
                if self.extra:
                    l,g,window,u=z[i,[0,1,2,11]].astype(float)*[25,15,80,60]
                    assert abs(h-window)<.0002
                else:l=g=u=0.
                p=combine(v,h,u,l,g,b['hp'],end,near)
                inp=r['features']
                if inp is not None:
                    meta=inp[:7]+[0.]*7
                    p.append(v+float(np.dot(meta,self.meta[:,0])))
                else:p.append(v)
                self.paths[r['state']]=p
                self.seen.append([r['state'],v,h,near,end,u,l,g,b['hp'],inp,p])
        return [self.paths[rt.hashboard(b)][MODES.index(self.route)] if not b['terminal']else t for b,t in zip(bs,vs)]
def natural():
    t=time.monotonic()
    beta=read(F/'evidence/beta.json')['modes']
    from frozen121 import fetch
    keys,d=fetch('value_dev')
    pos={r[7]:i for i,r in enumerate(keys)if r[1]=='N'}
    out=read(F/f'review/outputs/{KB}.gz')
    rows=[];census=Counter()
    for r in read(F/'evidence/fit.gz')['dev']:
        b=r['b'];idx=pos[sig(b)]
        l,g,h,u=np.array(out['z'][idx][0])[[0,1,2,11]]*[25,15,80,60]
        y,y1=r['yp'];v,h0,p=r['base']
        assert abs(h-h0)<.0002 and abs(v-out['mu'][idx][0]*80)<.0002
        plan=ev.forecast(b)
        if plan:plan['state']=ev.address(b)
        assert orjson.loads(orjson.dumps(plan))==r['plan']
        for mode in ('metadata','planning','simulation','both'):
            x=ev.design(b,v,h0,p,plan,r['sim'],mode,'residual')
            key=mode+'_residual'
            assert np.allclose(ev.calc(np.array([v,h0]),x,np.array(beta[key]),'residual'),r[key],rtol=0,atol=2e-6)
        end,near=r['both_residual']
        comb=combine(v,h0,u,l,g,b['hp'],end,near)+[r['metadata_residual'][0]]
        census.update(strict=int(bool(plan and plan['strict'])),states=1,plan=bool(plan),sim=bool(r['sim']),joint=bool(plan and r['sim']))
        for dx in (-1.,1.):
            test=combine(v,h0,u,l,g,b['hp'],end,near,dx)
            assert np.allclose(np.subtract(test,comb[:6]),[0,0,dx,0,dx,0],atol=1.e-9)
        rows.append([idx,keys[idx][2],y,y1,comb,h0,near,u,x])
    scores={}
    for name,group in [('all',rows),('available',[r for r in rows if r[-1]]),('joint',[r for r in rows if r[-1]and r[-1][5]*r[-1][6]])]:
        a=np.stack([np.r_[r[4]-np.float64(r[2]),r[5]-r[3],r[6]-r[3],r[7]-r[2]+r[3]]for r in group])
        scores[name]=dict(n=len(group),mae=abs(a).mean(0),bias=a.mean(0),same=int((a[:,-2]*a[:,-1]>0).sum()),cancel=int((a[:,-2]*a[:,-1]<0).sum()))
    print(census,scores['all'],flush=True)
    save(W/'frozen/natural.gz',dict(rows=rows,stats=scores,census=census))
def common(limit='96'):
    guard()
    import realign12
    model=ev.load()
    engine=Propagate(model,extra=True)
    jobs=read(F/'common/fixed.gz')
    t=time.monotonic()
    for n,item in enumerate(jobs[:int(limit)]):
        root=item['root'];dest=W/f'common/{root}.gz'
        if dest.exists():continue
        x=read(old.W/f'fixed/{root}.gz')
        aligned=read(F/f'aligned2/{root}.gz')
        assert aligned['key']==realign12.address(x['t'])
        engine.reset();engine.trials=aligned['trials']
        assert all(v['key']==aligned['key']for v in engine.trials.values())
        scores={}
        for mode in MODES:
            engine.route=mode
            scores[mode]=same(x,engine)
        for mode,ref in [('B','B12'),('E','E12')]:
            for key in ('c','values'):
                for a,b in zip(scores[mode][key],item['same'][ref][key],strict=True):
                    assert a==b or abs(a-b)<.0002,(root,key,a,b)
        check=[]
        job,msg=x['old'][0]
        class Reader:
            def score(self,q):
                self.bs=[r['end']for r in q['c_menu']]
                self.val=engine.prices(self.bs,q['deck'],1)
                if self.shock:self.val[self.shock[0]]+=self.shock[1]
                return None,self.val
        reader=Reader();engine.route='H'
        def inject(arg):
            reader.shock=arg
            return rt.adaptive7.aggregate(job,msg,x['t']['words'],reader)['values']
        orig=inject(None)
        idx=0
        for i in range(len(job['indices'])):
            for j,col in enumerate(msg['columns']):
                z=col[i]
                if z.get('error') or z['hp'] is not None:continue
                if orig[i] is not None and not check:
                    for delta in (-1,1):
                        after=inject((idx,delta))
                        expect=orig[:];expect[i]+=delta/len(msg['columns'])
                        assert all(a==b or abs(a-b)<1e-6 for a,b in zip(after,expect))
                        check.append([idx,i,j,delta,orig,after,len(msg['columns'])])
                idx+=1
        save(dest,dict(id=item['id'],root=root,key=aligned['key'],scores=scores,leaves=engine.seen,inject=check))
        if n%12==0:guard(False);print(n,time.monotonic()-t,flush=True)
    save(W/f'cost/common{time.time_ns()}.json',dict(n=int(limit),seconds=time.monotonic()-t))
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
