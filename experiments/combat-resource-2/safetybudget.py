
"""Check independence, reachability, rejection and isolation with external readers."""
from replaybudget import *
from devbudget import DEFAULT,equivalent
def readonly(q,r,pre,seed,path):
    if pre:q(**req(r),init=True,actions=pre);return q(init=True,ticket=seed,actions=path)
    return q(**req(r),init=True,ticket=seed,actions=path)
def locate(s,word):
    return next((i for i,v in enumerate(s['detail'])if v.startswith('PlayCard')and route(s,i)==word),None)
def missing(q,s,o):
    for word,cost in zip(o['word'],o['bill'],strict=True):
        i=locate(s,word)
        if i is None:
            b=s['board']
            return 'funds' if b['energy']<cost and any(word.startswith(c['kind']+'+')for c in b['hand'])else 'other'
        s=q(actions=[i])[0]
    return 'legal'
def fails(fn):
    try:fn()
    except (AssertionError,IndexError,ValueError,TypeError,KeyError):return 1
    raise AssertionError('corruption passed')
def corrupt(p,seq,ctr):
    # Alter receipts, never live environments or sealed actions.
    for kind in ['money','target','turn','double','event']:
        if ctr[kind]:continue
        a=copy.deepcopy(p);s=copy.deepcopy(seq)
        if kind=='money':
            if not max(a['charge']):continue
            i=a['charge'].index(max(a['charge']));s[i]['board']['energy']=a['charge'][i]-1
        if kind=='target':
            if not a['target']:continue
            j=a['target'][0];s[-2]['board']['enemies'][j]['hp']=0
        if kind=='turn':
            if len(s)<3:continue
            s[-2]['board']['turn']+=1
        if kind=='double':
            if len(s)<3 or not a['charge'][1]:continue
            s[1]['board']['energy']=0
        if kind=='event':a['event']['level']+=1
        ctr[kind]+=fails(lambda:payments(a,s))
def menu_fault(v,ctr):
    seen={}
    for i,a in enumerate(v['detail']):
        if a.startswith('DrinkPotion')and not ctr['potion']:
            slot=int(re.search(r'potion_slot: (\d+)',a)[1])
            b=v['board'];inv=b['potions']
            if len(inv)<2 or len(set(inv))<2:continue
            j=next(h for h,t in enumerate(inv)if t!=inv[slot])
            w=copy.deepcopy(v);belt=w['board']['potions'];belt[slot],belt[j]=belt[j],belt[slot]
            assert caption(v,i)!=caption(w,i)
            ctr['potion']+=1
        if a.startswith('PlayCard')and not ctr['duplicate']:
            word=route(v,i)
            if word in seen:
                assert seen[word]!=i and parse(v,i)==parse(v,seen[word])
                w=copy.deepcopy(v);slot=int(re.search(r'hand_idx: (\d+)',a)[1])
                w['board']['hand'][slot]['cost']+=1
                assert route(w,i)!=word and route(w,seen[word])==word
                ctr['duplicate']+=1
            seen[word]=i
def inspect_panel(q,r,y,ctr,revised):
    z=y['result'];seq=observe(q,r,None,z['tape'],0)
    checkfight(z,seq,0,ctr,revised=revised)
    for v in seq[:-1]:menu_fault(v,ctr)
    for step,_,_,_,x in z.get('log',[]):
        t=x.get('resource',{})
        if t.get('phase')!='trial':continue
        pre=z['tape'][:step];seeds=keys(step)
        assert t['shape']==shape(seq[step]['board'])
        selected={b['j']for b in t['methods'].values()}
        if t['source']is not None:selected.add(t['source'])
        for i in selected:
            p=t['pool'][i]
            s=readonly(q,r,pre,seeds[0],p['path'])
            payments(p,s)
            corrupt(p,s,ctr)
            ctr['paths']+=1
        for k,col in enumerate(t['probe']):
            if not col:continue
            p=t['pool'][t['source']]
            for i,o in enumerate(col['probe']):
                if o['fits'] or len(o['word'])<2:continue
                s=readonly(q,r,pre,seeds[k],p['path'])[-1]
                assert [c['kind']for c in s['board']['hand']]==col['hand'] and s['board']['energy']==col['energy']
                result=missing(q,s,o)
                assert result!='legal'
                ctr[result+str(i)]+=1
def inspect_all():
    f=locked();counts={}
    with closing(Paired())as q:
        for tag,folder in [('b2','pilot/b2'),('b3','pilot/b3'),('e','registered')]:
            ctr=Counter()
            for file in sorted((OUT/folder).glob('*.gz')):
                v=read(file)
                if tag=='e':
                    r=v['cases'][0]['r'];y=v['shadow']
                else:
                    r=v['r'];y=v['runs']['panel']
                    equivalent(y,v['runs']['T']);equivalent(y,v['runs']['off']);ctr['parity']+=1
                inspect_panel(q,r,y,ctr,tag!='b2')
            info(tag,ctr);counts[tag]=ctr
    for name in ['money','target','turn','double','event','potion','duplicate']:
        assert sum(row[name]for row in counts.values())>0,name
    info(save('safety.json',counts))
def hidden():
    f=locked();items=[]
    with closing(Connection('b3'))as h:
        for r in f['native']:
            z=get(f"native/full/main/{r['id']}.gz")['runs']
            for m,cfg in f['arms'].items():
                if not cfg.get('rule'):continue
                for step,turn,_,_,x in z[m]['result'].get('log',[]):
                    n=x.get('resource',{})
                    if not n.get('methods')or n['aa']==n['committed']:continue
                    salt=ticket(r,step,'hidden-'+m)
                    y=h.run(r,dict(cfg,at=step,ticket=salt))
                    assert first(y['result']['log'],step)==x
                    end=step+len(n['committed'])
                    assert y['result']['tape'][:end]==z[m]['result']['tape'][:end]
                    items.append(dict(id=r['id'],arm=m,at=step,salt=salt,key=sha(orjson.dumps(x))))
                    save(f"hidden/{r['id']}-{step}-{m}.gz",orjson.dumps(y))
            if r in f['rows']:
                a=get(f"registered/{r['id']}.gz")
                for g in a['cases']:
                    if not g['index']:continue
                    step=g['at'];salt=ticket(r,step,'hidden-shadow')
                    y=h.run(r,dict(rule=DEFAULT,at=step,ticket=salt))
                    assert first(y['result']['log'],step)==g['head']
                    items.append(dict(id=r['id'],arm='shadow',at=step,salt=salt,key=sha(orjson.dumps(g['head']))))
                    save(f"hidden/{r['id']}-{step}-shadow.gz",orjson.dumps(y))
            # Re-open T after speculative work in the same process.
            a=h.run(r,{})
            equivalent(a,z['T'])
            info(r['id'],len(items))
    info(save('hidden.json',dict(items=items,off=len(f['native']))))
if __name__=='__main__':globals()[sys.argv[1]]()
