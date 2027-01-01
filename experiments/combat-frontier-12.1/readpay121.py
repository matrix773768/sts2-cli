"""Second reader of complete legal forests, gross ledgers and payment deadlines."""
from reader121 import *
def lines(nodes,i):
    edges=[]
    while i>0:
        z=nodes[i];edges.insert(0,z)
        old=nodes[z['p']]
        assert old['masked']!=z['a']
        assert z['pass']==(old['m'][z['a']]=='EndTurn')
        i=z['p']
    return edges
def menu(raw,uid):
    n=raw['nodes'];state=n[0];foe=state['b']['enemies'][state['ids'].index(uid)]
    amount=foe['hp'];legal=[];closed=[];holes=0
    for i,leaf in enumerate(n):
        steps=lines(n,i);cmd=[v['a']for v in steps]
        if 'b'in leaf:
            if leaf['b']['choice']or uid not in leaf['ids']or any(v['pass']for v in steps):continue
            e=leaf['b']['enemies'][leaf['ids'].index(uid)]
            if alive(e):legal.append([amount-e['hp'],leaf['b']['block'],leaf['b']['energy'],cmd])
            continue
        if 'stop'in leaf or 'error'in leaf:
            holes+=int(leaf.get('stop')=='hive'or any(v['pass']for v in steps)or 'error'in leaf)
            continue
        if leaf.get('end',1)<=0:continue
        ev=sum((r['events']for r in steps),[])
        cost,heal=gross(ev)
        final=leaf['end']if 'end'in leaf else leaf['c']['hp']
        assert state['b']['hp']+heal-cost==final
        finish=next((k for k,v in enumerate(steps)if v['pass']),len(steps))
        before=n[steps[finish]['p']]if finish<len(steps)else {}
        rem=before['b']['enemies'][before['ids'].index(uid)]['hp'] if uid in before.get('ids',[])else None
        if rem is None or rem>=10**6:
            died=any(e[5]==uid and e[0]==foe['kind'].split('"')[1]and e[1]>0>=e[2]for k in steps[:finish]for e in k['events'])
            rem=0 if died else amount
        closed.append([cost,max(0,amount-max(rem,0)),cmd,heal,ev])
    return dict(actions=legal,closed=closed,holes=holes,cap=raw['unresolved'],hp=amount)
def solve(tab,d):
    best=min((x for x in tab['closed']if x[1]>=d),key=lambda a:(a[0],len(a[2]),a[2]),default=None)
    if tab['cap']:return ['truncated',None]
    if tab['holes']and(not best or best[0]):return ['uncertain',None]
    if best is None:return ['infeasible',None]
    return ['proved',best[0]]
def checkpaid(raw):
    x=raw['sides'];pairs=[]
    for side in x:
        if 'supply'not in side:return None
        t=side['supply']
        assert side['pre']==gross(side['events'])
        tab=dict(closed=[[a['paid'],a['damage'],a['tape'],a['heal'],a['events']]for a in t['leaves']],
             holes=len(t['unknown']),cap=t['trunc'])
        for c,d,seq,h,e in tab['closed']:assert [c,h]==gross(e)
        pairs.append(tab)
    cap=max(1,min(z['hp']for z in x)-raw['offset'])
    needs=[max(0,z['hp']-cap)for z in x]
    assert raw['cap']==cap and raw['d']==needs
    values=[solve(t,d)for t in pairs for d in needs]
    ok=[1 if s=='proved'else 0 if s=='infeasible'else None for s,v in values]
    status='complete'if all(ok)else 'flip'if any({ok[i],ok[i+2]}=={0,1}for i in range(2))else 'unknown'if None in ok else 'infeasible'
    assert raw['status']==status and [a for a,b in values]==[a for a,b in raw['result']]
    if status=='complete':
        aa,ab,ba,bb=[b for a,b in values];front=[gross(z['events'])[0]for z in x]
        parts=[ba-bb,aa-ba,aa-ab,ab-bb];tot=front[0]+aa-front[1]-bb
        assert tot==raw['total']and parts==raw['parts'] and raw['cost']==[aa,ab,ba,bb]
        return dict(root=raw['r']['root'],da=needs[0],db=needs[1],pre=front,cost=raw['cost'],parts=parts,total=tot)
def align(pr,r,key,i,version,with_menu):
    s=r['step'];seq=r['prefix']+r['actions'][i]
    raw=pr(r['id'],seq,depth=2 if with_menu else 0,pay=with_menu,fork=[s,key],trace=True)
    assert 'error'not in raw
    first=raw['trail'][s]
    assert sig(first['b'])==r['root']
    assert raw['trail'][-1]['m'][seq[-1]]=='EndTurn'
    uid=first['ids'][r['target_index']]if 'target_index'in r else next((u for u,e in zip(first['ids'],first['b']['enemies'])if alive(e) and first['b']['enemies'].count(e)==1),None)
    return raw,uid
def rect():
    guard();t=time.monotonic();stats=Counter();rows=[];origin=set();tags=Counter()
    with closing(Probe('pr3'))as pr:
        for file in sorted((W/'paid').glob('*/*.gz')):
            x=read(file);r=x['r'];phase=file.parent.name
            assert r['root']not in origin;origin.add(r['root'])
            stats[phase+'_'+x['status']]+=1
            z=checkpaid(x)
            if z is not None:rows.append(z)
            if x['status']not in ('complete','flip'):continue
            for j,y in enumerate(x['sides']):
                raw,uid=align(pr,r,x['key'],j,3,True)
                assert uid==y['uid']and y['d']==raw['nodes'][0]
                assert y['events']==sum((flatten_frame(a)for a in raw['trail'][r['step']:]),[])
                table=menu(raw,uid);assert table['hp']==y['hp']
                for i,d in enumerate(x['d']):
                    st,c=solve(table,d)
                    ss,w=x['result'][j*2+i]
                    assert ss==st
                    if ss=='proved':
                        assert w['paid']==c and any(a[2]==w['tape']and a[0]==c and a[1]>=d for a in table['closed'])
                        seq=r['prefix']+y['side'];v=pr(r['id'],seq+w['tape'],trace=True,fork=[r['step'],x['key']])
                        events=[]
                        for step in v['trail'][len(seq):]:
                            if step['cuts']:
                                events+=step['cuts'][0][1];break
                            events+=step['events']
                        assert events==w['events'] and gross(events)==[c,w['heal']]
                        tags.update(healing=w['heal']>0,hits=w['attack']>0,block=w['absorbed']>0,
                            victory=w['end']is not None,active=w['selfpay']>0)
            if len(origin)%32==0:guard(False)
    save(V/'audit/rect2.gz',dict(stats=stats,rows=rows,tags=tags,seconds=time.monotonic()-t))
    put(W/'deliver/rectangles.jsonl',b''.join(orjson.dumps(x)+b'\n'for x in rows if x['da']!=x['db']))
    print(stats,tags,time.monotonic()-t,flush=True)
def p4(group):
    guard();t=time.monotonic();stats=Counter();out=[];fields=[];fail=[]
    with closing(Probe('pr4'))as pr:
        for p in sorted((V/f'labels/{group}').glob('*')):
            x=read(p);r=x['r'];q=r['query'];k=r['id'];seq=r['prefix'];rows=x['rows']
            assert [u['key']for u in rows]==r['seeds'] and len(set(r['seeds']))==len(rows)>=8
            if r['plan']:tickets={(y['key'],y['side']):y for y in read(W/f'tickets/{group}/{p.name}')['rows']}
            export=[];bad=False;mom=np.zeros((2,3));mass=np.zeros(2);candidates=[[],[]]
            for u in rows:
                key=u['key'];record=[str(key),1/len(rows)]
                any_attack=False
                for i,item in enumerate(u['sides']):
                    at=len(seq)+len(r['actions'][i])-1;check=item['answer'];stats['sides']+=1
                    if r['plan']:
                        z=tickets[key,i];assert z['tape'][:at+1]==seq+r['actions'][i]
                        native=pr(k,z['tape'],trace=True,fork=[len(seq),key])
                        assert native['end']==z['hp']and sig(native)==item['proof']
                        answer=applicant(native,at,q)
                        if answer is None:
                            assert native['end']is not None
                            answer=[False,None]
                    else:
                        native,uid=align(pr,r,key,i,4,True)
                        if not native['nodes']:answer=[False,None]
                        elif sum(len(s['cuts'])for s in native['trail'][len(seq):])!=1:answer=[None,None]
                        elif uid not in native['nodes'][0]['ids']or not alive(native['nodes'][0]['b']['enemies'][native['nodes'][0]['ids'].index(uid)]):
                            answer=[None,None]
                        else:
                            table=menu(native,uid)
                            if q['op']=='maxDamage':
                                val=max([max(0,d)for d,b,e,w in table['actions']if b>=q['block']and e>=q['reserve']],default=None)
                                answer=[None,None]if table['cap']else [val is not None,val]
                            else:
                                assert q['op']=='minPaid'
                                any_attack|=any(e[0]=='launch121'and 'Attack'in e[4]for v in table['closed']for e in v[-1])
                                st,val=solve(table,0)
                                answer=[True,val]if st=='proved'else [False,None]if st=='infeasible'else [None,None]
                    assert answer==[check['hit'],check['value']],(k,u['key'],i,q,answer,check)
                    assert native['trail'][at]['b']==item['m']
                    candidates[i].append(sig(item['m']))
                    record+=answer
                    if answer[0] is None:mass[i]+=1/len(rows)
                    elif answer[0]:
                        v=answer[1];mom[i]+=[1,v,v*v]
                if q['op']=='minPaid'and not any_attack:bad=True
                export.append(record)
            assert all(len(set(x))==1 for x in candidates)
            assert np.allclose(mass,x['est']['missing'])
            if any(mass)or bad:fail.append([r['root'],mass,bad]);continue
            m=mom/len(rows);delta=m[0]-m[1]
            assert np.allclose(m,x['est']['means'])and np.allclose(delta,x['est']['delta'])
            contract=sig([r['root'],q])
            semantic='|'.join([q['op'],'pair'if q['other']is not None else 'player'if q['subject']else 'enemy',q['policy'],q['phase']+str(q['window']),q['unit']])
            out.append(dict(root=r['root'],donor=r['donor'],source=r['source'],task=r['task'],qa=contract,qb=contract,semantic=semantic,
                worlds=export,method='sample',delta=delta.tolist()))
            if len(out)%32==0:guard(False)
    print(group,len(out),len(fail),stats,time.monotonic()-t,flush=True)
    save(V/f'audit/p4{group}.gz',dict(rows=out,fail=fail))
    if group=='dev':put(W/'deliver/p4.jsonl',b''.join(orjson.dumps(r)+b'\n'for r in out))
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
