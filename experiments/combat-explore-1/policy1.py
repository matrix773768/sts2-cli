"""Online decisions receive only public bindings, the committed baseline and its menu."""
from entry1 import *
import math
@lru_cache(maxsize=1)
def prior():return read(Z/'prior.json')
@lru_cache(maxsize=None)
def weight(k):
    a=prior();m=a['med'][int(k.startswith('id/'))]
    return max(.5,min(3.,math.sqrt((10+m)/(10+a['counts'].get(k,0)))))
def draw(*v):return int(key('explore',*v)[:13],16)/float(2**52)
def wait(entry):
    r=draw(entry,'start')
    return 1 if r<.6 else 2 if r<.9 else 3
def length(entry):
    r=draw(entry,'span')
    return 1 if r<.5 else 2 if r<.8 else 3
def candidates(x):
    old=x['original'];seq=x['full']+x['prefix'];n=len(x['full'])
    assert len(seq)==len(x['paths'])
    if old in x['full']:played=x['paths'][x['full'].index(old)]
    else:
        assert len(old)==1
        played=[r for r in x['play'] if r[0]==old[0]]
    if played==None:return {},'unbound'
    oldtags={k for a in played for k in tags(a[1])}
    by=defaultdict(list);counts=Counter()
    for i,(a,p) in enumerate(zip(seq,x['paths'])):
        if not a or p==None:counts['unbound']+=1;continue
        if a==old or a[:len(old)]==old or old[:len(a)]==a:
            # A common first action does not itself imply a committed divergence.
            counts['same']+=1;continue
        if i<n and x['exits'][i] and not all(x['exits']):counts['terminal']+=1;continue
        fresh={k for row in p for k in tags(row[1])}-oldtags
        if not fresh:counts['same_mechanism']+=1
        for label in sorted(fresh):by[label].append(i)
    if by:return dict(by),'barrier_only' if all(i>=n for js in by.values() for i in js) else 'available'
    return {},'empty' if not seq else 'same_mechanism' if counts['same_mechanism'] else 'no_difference'
def select_tag(keys,u,v):
    ids=sorted(k for k in keys if k.startswith('id/'))
    fam=sorted(set(keys)-set(ids))
    group=(fam if u<.8 else ids) if fam and ids else fam or ids
    end=v*sum(weight(k) for k in group)
    for k in group:
        end-=weight(k)
        if end<0:return k
    return group[-1]
class Policy:
    def __init__(self,t):
        self.entry=t['entry'];self.J=wait(self.entry);self.until=self.J+2
        self.target=None;self.fired=None;self.prev=0;self.tried=defaultdict(set)
        self.records=[];self.changes=[];self.done=set()
    def respond(self,x,scores):
        t=x['turn'];s=x['ce1'];e=self.entry
        if t<self.J or t>self.until or t<=self.prev:return -1
        by,reason=candidates(x)
        item=dict(q=x,step=s,t=t,reason=reason,keys=sorted(by),selected=-1)
        self.records.append(item)
        if not by:return -1
        if self.target==None:
            keys=sorted(set(by)-self.tried[t]);self.tried[t].update(keys)
            if not keys:return -1
            p=-math.expm1(-.45*max(weight(k) for k in keys))
            u=draw(e,s,'activate');item.update(attempt=keys,p=p,u=u)
            if u>=p:return -1
            tag=select_tag(keys,draw(e,s,'channel'),draw(e,s,'label'))
            self.target=tag;self.fired=t;self.until=t+length(e)-1
        else:
            if self.target.startswith('id/'):return -1
            keys=[k for k in by if k.split('/')[0]==self.target.split('/')[0]]
            if not keys:return -1
            best=[k for k in keys if k not in self.done and k.split('/')[1] in ('trigger','use')]
            tag=select_tag(best or keys,0.,draw(e,s,'extend'))
        n=len(x['full']);seq=x['full']+x['prefix']
        scored=[i for i in by[tag] if i<n and scores]
        blind=[i for i in by[tag] if i not in scored]
        if scored and (not blind or draw(e,s,'route')<.5):
            i=max(scored,key=scores.__getitem__);kind='full'
        else:
            i=min(blind,key=lambda j:(x['rank'].index(seq[j][0]) if seq[j][0] in x['rank'] else 999,key('tie',e,s,seq[j]),j))
            kind='barrier' if i>=n else 'unscored'
        self.prev=t;self.done.add(tag)
        assert i in by[tag] and len(self.changes)<3
        item.update(tag=tag,selected=i,channel=kind,action=seq[i],
            cards=[a for a in x['paths'][i] if tag in tags(a[1])],until=self.until)
        self.changes.append(item)
        return i
    def log(self):
        return dict(J=self.J,H=length(self.entry) if self.fired else None,fired=self.fired,
            restore=self.until,target=self.target,records=self.records,changes=[v['step'] for v in self.changes])
def install(lab,nv):
    exchange=lab.bridge.run
    def bridge(job,score,extra,clocks,*args,**kwargs):
        if not getattr(lab,'policy',None):return exchange(job,score,extra,clocks,*args,**kwargs)
        state=[None]
        def inspect(q):
            a,v=score(q);state[0]=v;return a,v
        def choice(q):
            if 'ce1' not in q:return extra(q)
            scores=state[0] if len(q['full'])>=2 else None
            if scores!=None:assert len(scores)==len(q['full'])
            result=lab.policy.respond(q,scores);state[0]=None
            return result
        return exchange(dict(job,ce1=True),inspect,choice,clocks,*args,**kwargs)
    lab.bridge.run=bridge
    verify=nv.verify_isolated_b
    def verify_current(job,world,data):
        p=getattr(lab,'policy',None)
        if not p or not p.changes:return verify(job,world,data)
        # On a changed root the B gate must match the unmodified commitment.
        # All conditional proofs still use the exact physical prefix.
        rows={r['step']:r for r in p.changes};requests=[];logs={q['step']:q for q in world['search_log']}
        from statistics import fmean
        for q in data['b_receipts']:
            step=q['step'];path=q['path'];full=job['prefix']+world['tape'][:step]
            assert [s['key'] for s in q['samples']]==nv.first_world_key(job['seed'],len(full))
            if q['applied']:
                if step in rows:assert rows[step]['q']['original']==path
                else:assert world['tape'][step:step+len(path)]==path
            root=nv.make_root(job,full)
            requests.extend((r,nv.proof_job(root,r)) for r in q['samples'])
        dur=lab.audit.verify(requests) if requests else 0.
        for q in data['b_receipts']:
            quote=fmean(r['quote'] for r in q['samples']) if all(r['verified'] for r in q['samples']) else None
            assert quote==q['quote'] and q['applied']==(quote!=None and logs[q['step']]['scores'][q['chosen']]-quote>1)
        return dict(B=len(data['b_receipts']),submitted=sum(b!=None for a,b in requests),seconds=dur)
    nv.verify_isolated_b=verify_current
