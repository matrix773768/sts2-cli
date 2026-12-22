"""Read-only analysis of released actions. No fitting, action generation or model loading."""
from statistics_exam import *
from lesson import expert
from functools import lru_cache

@lru_cache(maxsize=131072)
def canon(seq):
    # Same local equivalence class as the demonstration preprocessor.
    out=list(seq)
    for j in range(2,len(out)):
        if out[j]in (CODE['*'],CODE['+']) and 2<=out[j-1]<out[j-2]<=CODE['target']:
            out[j-2],out[j-1]=out[j-1],out[j-2]
    return tuple(out)

def key(q,signal):
    return (*q[3:],signal if q.r==5 else 2)

def linked(h,scored,products,arm,seed,step,name):
    r=packet(h,scored,arm,seed,step,name)
    f=code_path(h,arm,seed,step,name)
    assert fh(f)==products[f.relative_to(h).as_posix()]
    c=unpack(f)['code']
    assert len(c)==len(r['hit'])
    return r['hit'],c

def account(live):
    h,c=run_id(live)
    reveal=Path('revealed.json') if live else h/'debug.json'
    assert reveal.is_file()
    z=bank(live)
    inv=js(h/'scores.json')['files'];stored=js(h/'predictions.json')['files']
    assert js(reveal)['verified']==js(h/'validation.json')['rows']
    out=make_writer(live);first,last=c['steps'][0],c['steps'][-1]
    tr=training()
    traces=set(canon(a) for _,q,s,a in tr)
    context=set(key(q,s) for _,q,s,a in tr)
    stems=set(q for _,q,s,a in tr)
    base=general(z)
    ix=[];refs=[];rawrefs=[];groups=defaultdict(list)
    for j,(tag,i,q,w,truth) in enumerate(base):
        if not tag.startswith(('early|','late|')):continue
        assert q not in stems
        ix.append(j)
        x=expert(q,w[3]);b=canon(x);rawrefs.append(x);refs.append(b)
        u=key(q,w[3])in context;v=b in traces
        groups[(u,v)].append(len(ix)-1)
    assert sum(map(len,groups.values()))==len(ix)
    controls=[];breakdown=[];changes=[];paired=[];allrows=0
    for arm in c['arms']:
        for seed in c['seeds']:
            a,actions=linked(h,inv,stored,arm,seed,last,'general')
            seq=[tuple(actions[i])for i in ix];hit=a[ix]
            standard=np.array([canon(x)==b for x,b in zip(seq,refs)])
            literal=np.array([x==b for x,b in zip(seq,rawrefs)])
            assert not (standard&~hit).any()
            for (u,v),sel in sorted(groups.items()):
                controls.append(dict(arm=arm,seed=seed,control_seen=int(u),program_seen=int(v),n=len(sel),
                    solved=int(hit[sel].sum()),same_text=int(literal[sel].sum()),same_normal=int(standard[sel].sum()),
                    solved_other=int((hit[sel]&~standard[sel]).sum()),distinct_ref=len({refs[t]for t in sel})))
            for w in c['words']:
                samples=wordset(z,w);parts=partitions(samples)
                five=['solo','other','score','cover','later']
                parts['basic']=np.concatenate([parts[k]for k in five[:3]])
                parts['all_new']=np.concatenate([parts[k]for k in five])
                parts['early']=np.concatenate([v for k,v in parts.items()if k.startswith('old-early')])
                parts['familiar']=parts['old-familiar|seen']
                target=[canon(expert(q,world[3]))for _,_,q,world,_ in samples]
                grid={}
                origin=dict(arm=arm,seed=seed,word=w)
                for step in (first,last):
                    ref=None
                    for n in c['doses']:
                        hit,seq=linked(h,inv,stored,arm,seed,step,f'w{w}-{n}')
                        std=np.array([canon(tuple(x))==b for x,b in zip(seq,target)])
                        assert not (std&~hit).any()
                        allrows+=len(hit)
                        query=dict(**origin,step=step,shots=n)
                        grid[step,n]=hit
                        if n==0:ref=hit
                        for label in five+['early','familiar','basic','all_new']:
                            sel=parts[label]
                            breakdown.append(dict(**query,part=label,n=len(sel),answers=hit[sel].sum(),normalized=std[sel].sum()))
                        for label in ['early','familiar','basic','all_new']:
                            sel=parts[label]
                            changes.append(dict(**query,part=label,**transition(ref[sel],hit[sel])))
                for label in five+['basic','all_new']:
                    idx=parts[label]
                    cap=idx[~(grid[first,0][idx]|grid[last,0][idx])]
                    for n in c['doses']:
                        early=grid[first,n][cap];late=grid[last,n][cap]
                        paired.append(dict(**origin,part=label,shots=n,raw_n=len(idx),**transition(early,late)))
        safety()
    out('exam-coverage',controls)
    out('exam-recognized',breakdown)
    out('exam-recall',changes)
    out('exam-common-errors',paired)
    rec=dict(script=fh('audit_transfer.py'),source=fh(reveal),adaptations=allrows,
         core=len(ix),distinct_reference=len(set(refs)),training_reference=len(traces),
         control_keys=len(context),novel=len(set(refs)-traces),unique_questions=len({base[i][2] for i in ix}))
    print(put('transfer-audited.json'if live else h/'transfer.json',rec),allrows)
if __name__=='__main__':
    assert sys.argv[1]in ('dress','live')
    with job('transfer-audit-'+sys.argv[1]):account(sys.argv[1]=='live')
