"""Bind upstream runtime to new storage and reject online reads from historical output."""
from lab10 import *
import host9 as v
from host9 import h,j,n,f7,ad,truth7,public7,ExitStack
import play7,matches7,ring7
for obj in (v,n,j,h,h.old,h.host5,h.host6,h.clk,play7,matches7,ring7):
    obj.H=obj.HOST=H;obj.W=W;obj.D=D
    obj.guard=guard
deny=tuple(os.path.normcase(str(k)+os.sep)for k in [W9,H9,W/'labels',W/'scout',W/'features',W/'confirm'])
previous=h.host5.Fence.hook
def fence(self,event,args):
    if event=='open'and args[1] and any(x in args[1]for x in 'wxa'):return previous(self,event,args)
    if event=='open'and isinstance(args[0],str)and os.path.normcase(os.path.abspath(args[0])).startswith(deny):
        self.fail('data10')
    return previous(self,event,args)
h.host5.Fence.hook=fence
def book():return get(H/'index.json')
def prefix(r):return h.bdata(r)
def short(c):
    if 'error'in c:return dict(error=c['error'])
    return dict(hp=c['hp'],bound=c.get('bound'))
class Capture(j.Joint):
    def final(self,pick,scores,reason):
        ins=super().final(pick,scores,reason)
        assert self.steps[0]['job']['indices']==list(range(len(self.words)))
        data.append(dict(q=self.q,words=self.words,cols=[[short(c) for c in row]for row in self.boards[:2]],
             plan=pick,fast=self.provisional,base=self.steps[0]['values'],scores=scores,special=bool(self.special)))
        return ins
data=[]
def endpoints(obj):
    # Deterministic C-menu arguments are the public end states, never the scores.
    pairs={tuple(p['actions']):p['end'] for p in obj.rows}
    return [pairs.get(tuple(w)) if not any(
        e.get('event') and e['prefix']+[e['reveal_action']]==w for e in obj.q['prefixes']) else None for w in obj.words]
class Record(Capture):
    def final(self,*args):
        v=super().final(*args);data[-1]['known']=endpoints(self)
        return v
def setup():
    eng=n.start()
    public7.dispatch=Capture
    return eng
def select(stage):
    src=book();pil=set(verify('BASE')['pilot'])
    if stage=='demo':
        return [r for cell in CELLS for r in [s for s in src.values()if s['donor'] in pil and s['cell']==cell][:2]]
    return sorted([r for r in src.values() if r['split']==stage],key=lambda x:sig([stage,x['id']]))
def collect(stage,part='0',parts='1'):
    path=W/('scout'if stage=='demo'else 'collect');tag='collect'+stage+part
    if stage!='demo':verify('DESIGN')
    initial=tick(tag,True)
    entries=select(stage)[int(part)::int(parts)]
    if stage=='demo':
        entries=[dict(r,lab=get(U/'labObs/Plan'/(r['id']+'.gz'))['sha'])for r in entries]
    cases=[(r,prefix(r))for r in entries if not(path/(r['id']+'.gz')).exists()]
    with closing(setup())as e:
        if stage!='demo':public7.dispatch=Record
        counts=Counter()
        for index,(r0,b)in enumerate(cases):
            r=r0.copy();prev=r.pop('lab',None)
            k=r['id'];target=path/(k+'.gz')
            if target.exists():continue
            guard(False);data.clear()
            x=e.run(b,j.cfg('Plan'))
            state=x['world']
            if prev:
                sample=dict(case={a:c for a,c in r.items()if a!='split'},b=b,mode='Plan',cfg=e.opts,result=x)
                assert h.sig(truth7.semantic(sample))==prev,k
            seq=state['tape'];logbook={l['step']:l for l in state['search_log']}
            assert len(data)==len(set(s['q']['step']for s in data))
            for u in data:
                at=u['q']['step'];f=logbook[at]['f6']
                assert f['offer']['words']==u['words']and f['pick']==u['plan']
                u['prefix']=seq[:at]
                u['barriers']=[p['prefix']+[p['reveal_action']]for p in logbook[at]['prefixes']if p.get('event')]
                for a in u['words']:
                    assert a and all(a[:len(b)]!=b or a==b for b in u['barriers'])
                counts['multi']+=int(len(u['words'])>=2)
            log(target,dict(r=r,menus=data,wall=x['wall'],outcome=state['settled'][0]['hp'],tape=seq,old=prev,
               roots=len(logbook)))
            counts['fights']+=1;counts['menus']+=len(data)
            if index%10==0 or stage=='demo':print(index,k,len(data),counts,flush=True);tick(tag)
        identity=e.identity();assert not identity['denied']
        log(H/(tag+'.json'),dict(identity=identity,start=initial,end=tick(tag),counts=counts))
if __name__=='__main__':collect(*sys.argv[1:])
