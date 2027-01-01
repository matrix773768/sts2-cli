"""DEV-only after-lock diagnostics. Intervene only in complete conditional C laws.
Play matched commitments in separate Plan futures, without any answer overrides.
"""
from runtime12 import *
import copy
from native12 import Probe,battle
from questions12 import queries
from source11 import h
from swap_f6 import paired
from fixed11 import same
from measures12 import stats,code
caught=[]
class Tap(Extra):
    def update(self,msg):
        caught.append((self.q['step'],self.job,copy.deepcopy(msg)))
        return super().update(msg)
def collect():
    guard()
    init(['B12'])
    subjects=read(W/'review/chance.gz')['start']
    data={x['id']:battle(x['id'])for x in subjects}
    with closing(connect())as host:
        a.public7.dispatch=Tap
        for k,b in data.items():
            dest=W/f'audit_only/trace/{k}.gz'
            if dest.exists():continue
            caught.clear()
            y=play(host,b,'B12')
            log=y['world']['search_log']
            save(dest,dict(steps=log,tape=y['world']['tape'],parts=caught))
        assert not host.identity()['denied']
def counter(stage,old,words,match,delta):
    # Use the original comparison and cutoff rules with the same public trial set.
    q=dict(t=dict(words=words),arms=dict(Plan=dict(log=stage)),old=old)
    engine=net.Quotes(ev.load())
    class One:
        def prices(self,bs,deck,dep):
            values=engine.prices(bs,deck,dep)
            return [x+delta if dep==1 and code(b)==match else x for b,x in zip(bs,values)]
    return same(q,One())
def prep():
    guard();out=[];diag=[]
    for ex in read(W/'review/chance.gz')['start']:
        k=ex['id'];d=read(W/f'audit_only/trace/{k}.gz')
        for _,_,msg in d['parts']:
            if 'table7'in msg:balance7.unpack(msg['columns'],msg.pop('table7'))
        assert d['tape']==next(z['record']['tape']for z in read(W/'trace/uses.gz')['records']if z['r']['id']==k)
        goal=read(old.W/f"exhaustive/{ex['stem']}.gz")['c']
        assert ex['c']==sig(goal)
        match=code(goal);found=False
        for row in d['steps']:
            if not row.get('f6'):continue
            f=row['f6'];step=row['step']
            source=[(job,msg)for i,job,msg in d['parts']if i==step]
            if not source:continue
            job,msg=source[0]
            entries=[(u,j)for u,col in enumerate(msg['columns'])for j,r in enumerate(col)if r.get('bound')==goal]
            if not entries:continue
            words=f['offer']['words'];v=f['result7']
            assert job['depth']==1 and len(source)==len(v['steps'])
            picks=[]
            for amount in ex['change']:
                delta=amount[0]-ex['change'][0][0]
                if len(source)>1:res=counter(row,source,words,match,delta)
                else:
                    val=v['steps'][0]['values'][:]
                    for u,j in entries:val[j]+=delta/len(msg['columns'])
                    initial=adaptive7.rank(val,1.)[1]
                    res=dict(c=val,values=val,first=initial,pick=initial)
                picks.append(res)
            assert picks[0]['pick']==f['pick']
            arms=[r['pick']for r in picks]
            chosen=list(dict.fromkeys(arms+[job['indices'][j]for u,j in entries]))
            if len(chosen)==1 and len(words)>1:
                z=picks[0]['c'];idx=chosen[0]
                alts=[i for i,y in enumerate(z)if i!=idx and y!=None]
                if alts:chosen.append(min(alts,key=lambda j:abs(z[j]-z[idx])))
            s=d['tape'][:step]
            tag=ex['stem']
            diag.append(dict(id=k,tag=tag,step=step,matches=entries,menu=words,real=f['pick'],steps=len(source),picks=picks,
                 threshold=1 if len(source)<4 else .3,indices=job['indices'],reason=v.get('reason'),state=match))
            out.append(dict(id=k,tag=tag,stem=tag,actions=chosen,prefix=s,words=[words[i]for i in chosen],arms=arms))
            found=True;break
        assert found,k
    for r in read(W/'pairs/dev.json'):
        if not r['root'].startswith(('b8586d8b3','7f1e81c10','855ce0d3e')):continue
        out.append(dict(id=r['id'],tag=r['root'],prefix=r['prefix'],actions=[0,1],words=r['actions']))
    assert len(out)==8
    save(W/'audit_only/counter.gz',diag)
    save(W/'audit_only/roster.json',out)
    if not (W/'audit_only/intent.json').exists():
        save(W/'audit_only/intent.json',dict(roster=digest(W/'audit_only/roster.json'),cols=16,stamp=guard(),
            scope='Exploratory only. Same-menu offline changes for all five fully integrated draws. Three native stock examples. No new policy.'))
    print('choices',[(v['id'],v.get('arms'),v['actions'])for v in out],flush=True)
def tickets():
    assert read(W/'audit_only/intent.json')['roster']==digest(W/'audit_only/roster.json')
    jobs=[(t,battle(t['id']))for t in read(W/'audit_only/roster.json')]
    with closing(connect())as host:
        for i,(x,b)in enumerate(jobs):
            guard()
            dest=W/f"audit_only/raw/{x['tag']}.gz"
            if dest.exists():continue
            results=[];s=x['prefix'];idx=len(s)
            for world in range(16):
                key=1210700000000000+100003*i+world
                for j,word in enumerate(x['words']):
                    tape=s+word
                    raw=play(host,b,'Plan',dict(audit_force=tape,resalt_at=idx,resalt_key=key))
                    y=raw['world'];assert y['tape'][:len(tape)]==tape
                    results.append([world,key,j,y['tape'],y['settled'][0]['hp'],raw['wall']])
            save(dest,dict(r=x,rows=results))
            print(x['tag'],len(results),flush=True)
        assert not host.identity()['denied']
def verify():
    from law12 import enumerate_answers
    from native12 import moves
    h.setup();results=[]
    with closing(Probe())as pr,closing(h.port.Paired())as observer:
        for i,x in enumerate(read(W/'audit_only/roster.json')):
            tag=x['tag'];s=x['prefix'];k=x['id']
            raw=read(W/f'audit_only/raw/{tag}.gz')
            assert raw['r']==x
            bundle=[]
            for world,key,j,tape,hp,timing in raw['rows']:
                assert key==1210700000000000+100003*i+world
                frame=paired(observer,battle(k),tape,len(s),key)
                z=pr(k,tape,fork=[len(s),key],trace=True)
                assert z['end']==frame[-1]['settled']==hp
                assert [t['index'] for t in frame[1:]]==tape
                assert all(t['m'][t['a']]==frame[m]['detail'][tape[m]] for m,t in enumerate(z['trail']))
                costs=np.array([sum(max(0,u-v)for u,v in t['paid'])for t in frame[1:]])
                prefix=s+x['words'][j];at=len(prefix)
                tail=[(r['i'],c[0])for r in z['trail'] if r['i']>=at-1 for c in r['cuts']]
                windows=[tail[n][1]['hp'] if len(tail)>n else hp for n in [0,1,2,4]]
                bundle.append(dict(k=k,world=world,j=j,key=key,hp=hp,seconds=timing,h=windows,
                    paid_first=int(costs[len(s):at].sum()),paid_after=int(costs[at:].sum()),full=sig(frame[-1])))
            results.append(dict(x=x,bundle=bundle,means=[[j,st.fmean(y['hp']for y in bundle if y['j']==j)]for j in range(len(x['words']))]))
    save(W/'review/counter.gz',results)
    print([s['means']for s in results])
if __name__=='__main__':
    for fn in sys.argv[1:]:globals()[fn]()
