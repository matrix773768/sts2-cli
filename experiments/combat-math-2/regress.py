from machine2 import *
from pair import Candidate,cold
from trial import Probe,recipe,fight,plain
def timing(tag):
    guard=guarded('build');item=inputs('build',['21121'])['21121'];guard(item['r'])
    p=Bound(guard);p.bind(item);u=Unit(tag);legacy=Wide('w8')
    x=read(M/'qa/conflict-build-21121-new.gz')
    assert x['entry']==item['r']['entry_key']
    inp=item['request'];tape=x['tape']
    seq=p(**inp,actions=tape);f=check.history(seq[0],inp);g=Game(f);s=g.init
    records=[];counts=Counter()
    try:
        for j,nf in enumerate(seq[1:]):
            menu=check.compare(g,s,u,f);a=next(k for k,i in menu.items()if i==tape[j])
            if j==6:
                bad=legacy.step(g,s,a)[4][0][1]
                assert bad[22]==8 and nf['board']['block']==5 and nf==x['history'][j]['after']
            s,paid,w,d=check.audit_edge(g,s,a,u,f['board']['hp'],nf);f=nf
        assert s[22]==5 and s[27]==2
        def visit(prefix,state,fr):
            acts=check.compare(g,state,u,fr);b=fr['board']
            assert b['block']==5 and b['choice']and b['choice']['max']==2 and b['choice']['skip']
            assert len(b['choice']['picked'])==len(prefix)
            for i,desc in enumerate(fr['detail']):
                more=prefix+[i];next1=p(**inp,actions=tape+more)[-1]
                assert next1['index']==i
                # Multiple interchangeable physical entities map to the same effect.
                if i in acts.values():act=next(a for a,v in acts.items()if v==i)
                else:
                    import re
                    k=int(re.findall(r'\d+',desc)[0])
                    act=65+g.slot(b['choice']['options'][k][2])
                    assert act in acts
                y,paid,w,d=check.audit_edge(g,state,act,u,b['hp'],next1)
                z=next1['board']
                assert w==d and paid==0 and z['block']==(5 if z['choice']else 8)
                rec=dict(prefix=more,action=act,physical=desc,block=z['block'],weight=[w,d],hash=sha(raw(next1)))
                records.append(rec)
                if z['choice']:counts['waiting']+=1;visit(more,y,next1)
                else:
                    counts['complete']+=1;counts['skip']+=int(act==81)
                    choices=check.compare(g,y,u,next1);assert 0 in choices
                    fin=p(**inp,actions=tape+more+[choices[0]])[-1]
                    _,loss,ww,dd=check.audit_edge(g,y,0,u,z['hp'],fin)
                    rec.update(next_loss=loss,next_weight=[ww,dd],next_hash=sha(raw(fin)))
                    counts['next']+=1
        visit([],s,f)
        # Artificial interleaving of an incoming read, not a legal play while pending.
        assert max(0,8-s[22])==3 and max(0,8-bad[22])==0
        print('pending',tag,counts,flush=True)
        save(f'qa/timing-{tag}.gz',dict(prev=hashfile(M/'qa/conflict-build-21121-new.gz'),tape=tape,records=records,counts=counts))
    finally:p.close();u.close();legacy.close()
def old():
    p=Probe('g3');baseline=Wide('w8');u=Solver('w','wl');rows=[]
    try:
        for idx,r in enumerate(read(M/'stress/16.gz')):
            f,=p(**req(r['s'],r['i'],r['cell']));assert sha(raw(f))==r['root']
            record=[]
            for k,v in ([('prior',baseline),('fixed',u)]if idx//4%2 else [('fixed',u),('prior',baseline)]):
                x=quote(v,f);q=x['answer'];ref=r['runs']['w8']
                assert signature(q)==signature(ref) and all(q[a]==ref[a]for a in ('edges','nodes','leaves','memo','lookups'))
                record.append(dict(arm=k,**x))
            rows.append(record)
    finally:p.close();u.close();baseline.close()
    print('w8',len(rows),[sum(y['wall']for row in rows for y in row if y['arm']==k)*1e-9 for k in ('prior','fixed')],flush=True)
    save('qa/historical.gz',rows)
def compact():
    lab=Probe();u=Candidate('q1');logs=[]
    try:
        for j in range(4):
            for a,b in read(M/f'serial/{j:04}.gz')['logs']:
                x=next(y for y in (a,b)if y['arm']=='M')
                seq,tape,rec=fight(lab,u,x['n'],x['i'],x['a'],recipe('G6',x['i'],x['a']))
                assert tape==x['tape'] and sha(raw([plain(v)for v in seq]))==x['digest']and cold(rec)==cold(x['record'])
                logs.append(dict(i=x['i'],a=x['a'],record=rec,tape=tape,digest=x['digest']))
    finally:lab.close();u.close()
    assert len({(q['i'],q['a'])for q in logs})==28
    save('qa/q1.gz',logs);print('q1',len(logs))
if __name__=='__main__':
    for item in sys.argv[1:]:
        if item=='old':old()
        elif item=='compact':compact()
        else:timing(item)
