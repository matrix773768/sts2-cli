"""Second reader. Only the official execution service and evidence formats shared."""
from lab121 import *
import numpy as np
from observe121 import Probe
V=W/'v4'
def gross(events):
    delta=[e[1]-e[2]for e in events if e[0]=='rep9d_hp']
    return [sum(d for d in delta if d>0),-sum(d for d in delta if d<0)]
def flatten_frame(s):
    return sum([list(c[1])for c in s['cuts']],[])+s['events']
def lookup(raw,at,h,phase):
    frames=raw['trail']+raw.get('nodes',[])[:1];index=0;seen=[]
    for action in range(at,len(raw['trail'])):
        f=frames[action]
        for j,(c,y,ids)in enumerate(f['cuts']):
            seen+=y
            index+=1
            if h!=index:continue
            if phase=='C':return dict(b=c,ids=ids),seen,action
            if j+1<len(f['cuts'])or action+1>=len(frames):return None
            return frames[action+1],seen+f['events'],action+1
        seen+=f['events']
    return None
def alive(e):return 0<e['hp']<1000000
def applicant(raw,at,q,local=None,no_h=False):
    frames=raw['trail']+raw.get('nodes',[])[:1]
    obs=frames[at];h=1 if no_h else q['window']
    stop=lookup(raw,at,h,q['phase'])
    if not stop:return None
    f,events,i=stop;b=f['b']
    op=q['op'];val=1
    if q['task']in ('Q5','R3'):
        a=obs['ids'][q['target']]
        t=obs['ids'][q['other']]if q['other']is not None else None
        end={u:e for u,e in zip(f['ids'],b['enemies'])}
        name=obs['b']['enemies'][q['target']]['kind'].split('"')[1]
        idx=[j for j,z in enumerate(events)if z[0]==name and z[5]==a and z[1]>0>=z[2]]
        live=t in end and alive(end[t])
        hits=[e for e in events[idx[0]+1:]if e[0]=='player'and e[4].endswith('#'+str(t))]if idx else []
        returned=False;knocked=False;joined=False
        for r in frames[at:i+1]:
            if set(r['ids'])-set(obs['ids']):joined=True
            if a in r['ids']:
                foe=r['b']['enemies'][r['ids'].index(a)]
                if knocked and alive(foe):returned=True
                if foe['hp']<=0:knocked=True
        if op=='afterDown':
            ok=bool(idx)and live
            val=sum(e[6]for e in hits)
        elif op=='returning':ok=returned
        elif op=='defeated':ok=bool(idx)
        elif op=='entry':ok=joined
        elif op=='stillReady':ok=live and end[t]['intent']is not None
        elif op=='launch':ok=bool(hits)
        else:raise ValueError(op)
    else:
        name=q['subject'];val0=dict(obs['b']['powers']).get(name,0);v=dict(b['powers']).get(name,0)
        triggers=[e for e in events if e[0]=='growth121']
        used=any(e[0]=='spend121'and e[4]==name for e in events)and v<=0
        expired=not used and v<=0 and any(e[0]=='tick121'and e[4]==name for e in events)
        if op=='stock':ok=v>0;val=v
        elif op=='growth':ok=bool(triggers);val=sum(e[6]for e in triggers)
        elif op=='trigger':ok=bool(triggers)
        elif op=='used':ok=used
        elif op=='expiry':ok=expired
        elif op=='available':
            ok=False
            if v>0:
                for j,a in enumerate(f['m']):
                    if j==f['masked']or 'PlayCard'not in a:continue
                    u=b['hand'][int(a.split(': ')[1].split(',')[0])]
                    if u['card_type']=='Attack'and u['damage']>0:ok=True
        elif op=='joint':
            if not local:return None
            ok=any(dict(pw).get(name,0)>0 and e>=q['reserve']and g>=q['block']for _,g,e,w,n,pw in local['live'])
        elif op.startswith('paymentIf'):
            ok=(v>0)if op=='paymentIfActive'else expired and val0>0
            val=gross(events)[0]
        else:raise ValueError(op)
    return [bool(ok),val if ok else None]
def timeline_export(v,obs,phase,pr):
    i=obs['i'];k=v['id'];seq=v['tape'];data=v['full']
    answers={(q['op'],q.get('subject'),q['window'],q['target'],q['other']):a for q,a in obs['labels']if q['phase']=='D'}
    for (op,name,h,ia,ib),a in answers.items():
        if h!=1 or op not in ('stock','afterDown'):continue
        if not all((op,name,w,ia,ib)in answers for w in (2,4)):continue
        if op=='afterDown':
            start=data['trail'][i];uid=start['ids'][ia];att=start['ids'][ib]
            foe=start['b']['enemies'][ia]['kind'].split('"')[1]
            _,events,_=lookup(data,i,1,'D')
            if not any(e[0]==foe and e[5]==uid and e[1]>0>=e[2]for e in events):continue
        x=pr(k,seq,trace=True);assert x==data
        row=dict(root=obs['key'],family='Q6'if name else 'Q5',id=k,at=i,frames={})
        if name:row['power']='player#0/'+name
        else:
            row.update(down='e#'+str(uid),attacker='e#'+str(att),events=[])
            for j,e in enumerate(lookup(x,i,4,'D')[1]):
                if e[0]==foe and e[5]==uid and e[1]>0>=e[2]:row['events'].append([j,'down',row['down'],0])
                if e[0]=='player'and e[4].startswith('enemy:'):row['events'].append([j,'launch','e#'+e[4].split('#')[-1],e[6]])
        for w in (1,2,4):
            f,events,_=lookup(x,i,w,'D');entry=answers[op,name,w,ia,ib]
            # Boundary sentinel makes the cut strictly increasing even with no damage.
            cut=len(events)+w
            info=dict(phase='D',cut=cut,answer=entry['value']or 0)
            if name:info['powers']={'player#0/'+k:v for k,v in f['b']['powers']}
            else:
                # The conditional P4 indicator also requires B alive. The path
                # counter here must include attacks by B before it retired.
                info['answer']=obs['launches'][str(w)]
            row['frames'][str(w)]=info
        if not name:
            for event in row['events']:
                event[0]+=sum(event[0]>=len(lookup(x,i,w,'D')[1])for w in (1,2,4))
        yield row
def panel(group):
    guard();t=time.monotonic();stats=Counter();roots=defaultdict(set);matrix=[];cases=Counter()
    with closing(Probe('pr4'))as pr:
        for p in sorted((V/f'panel/{group}').glob('*')):
            a=read(p);v=read(V/f'events/{group}/{p.name}');k=v['id']
            checked=False
            for alt in ('rows','extra'):
                for z in a[alt]:
                    raw=z.get('trace',v['full']);at=z['i']
                    if alt=='extra':
                        tape=v['tape'][:at]+[s['a']for s in raw['trail'][at:]]
                        assert pr(k,tape,trace=True)==raw
                    elif not checked and group=='dev':
                        assert pr(k,v['tape'],trace=True)==raw;checked=True
                    for q,ans in z['labels']:
                        stop=lookup(raw,at,q['window'],q['phase'])
                        local=a['local'].get(str(stop[-1])) if stop else None
                        found=applicant(raw,at,q,local)
                        assert found==[ans['hit'],ans['value']],(k,alt,at,q,found,ans)
                        stats[q['op']]+=1
                        if found[0]:roots[q['op']].add(z['key'])
                        if alt=='rows'and q['window']==2 and q['phase']=='D':
                            if q['op']=='afterDown'and q['target']<q['other'] or q['op']=='stock'and q['subject']=='Strength':
                                matrix.append([q['task'],z['key'],a['donor'],found[0],at,k])
            if len(stats)%40==0:guard(False)
    print(group,stats,{op:len(s)for op,s in roots.items()},time.monotonic()-t,flush=True)
    save(V/f'audit/time{group}.gz',dict(stats=stats,roots={k:len(s)for k,s in roots.items()},matrix=matrix))
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
