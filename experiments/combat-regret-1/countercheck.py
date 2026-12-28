"""Read the raw policy records again. Use rational distances in quantized units and matched world totals."""
from reconcile import bootstrap, equal
from lab import *
def controls():
    pins();points=get('readout/points.gz');cursor=0
    costs=defaultdict(lambda:defaultdict(list));audit=Counter();matched=defaultdict(Counter)
    quote=defaultdict(Counter);billed=Counter();doses=Counter()
    for ix in range(512):
        x,qs=read('panel',ix);r=get(f'contrast/{ix%128}.gz');b=x['v']
        for key,v in r['games'][str(ix)].items():
            assert v['B'][0][1] and sum(m[3]for m in v['T'])==v['B'][0][0]
            audit.update(games=1,segments=len(v['T']),moves=sum(m[2]for m in v['T']))
            costs['E'+key][ix%128].append(b['B'][0][0]-v['B'][0][0])
            for game,sign in [(v,1),(b,-1)]:
                for t in game['T']:
                    actions=t[1].to_bytes(t[2],'little')
                    doses[key,'use']+=sign*sum(m in DRINK for m in actions)
                    doses[key,'drop']+=sign*sum(m in DROP for m in actions)
        for q in qs:
            pt=points[cursor];cursor+=1
            assert pt['ix']==ix and pt['h']==q['id']
            sig=pt['s'];alt=r['quotes'][sig]
            menu=[a[19:21]for a in q['a']]
            rawchoice=menu[q['idx']]
            labels={'E'+k:[t['path'],t['l']]for k,t in alt.items()}
            labels['static']=menu[min(range(q['n']),key=lambda k:q['a'][k][8])]
            for key,item in labels.items():
                same=(key=='static'or menu==[a[19:21]for a in alt[key[1:]]['a']])
                for which in ('all','identical' if same else 'different'):
                    matched[key,which].update(n=1,changed=item!=rawchoice,comparable=item in menu,same=same)
            cert=get(('main'if pt['level']==160000 else 'more')+'/'+sig+'.gz')
            root=cert['RS'][-1][3]
            for a,t in zip(q['a'],cert['RC'][-q['n']:],strict=True):
                if a[1:3]!=a[19:21]:
                    audit['short']+=1;continue
                low=max(root,t[5]);hi=t[6]
                for tag,keep in [('all',True),('tight',(hi-low)*100<=Q),('exact',hi==low)]:
                    if not keep:continue
                    v=quote[tag];v['n']+=1;v['both_finite']+=hi<INF
                    for pred,col in [('static',8),('backed',9)]:
                        delta=a[col]*Q
                        v[pred+'_abs_min']+=max(0,delta-hi*10**9,low*10**9-delta)
                        v[pred+'_abs_max']+=max(abs(delta-hi*10**9),abs(delta-low*10**9))
    assert cursor==len(points)
    for r in tab('PLAY.csv'):
        d=costs[r['name']];assert len(d)==128 and all(len(t)==4 for t in d.values())
        assert int(r['total'])==sum(map(sum,d.values()))
        assert int(r['doses'])==doses[r['name'][1:],'use'] and int(r['discard'])==doses[r['name'][1:],'drop']
        bootstrap([sum(d[i])/4 for i in range(128)],r)
    for r in tab('CHOICES.csv'):
        for k,t in matched[r['name'],r['filter']].items():assert int(r[k])==t
    for r in tab('QUOTES.csv'):
        v=quote[r['subset']]
        for k,t in v.items():
            if '_abs_'in k:
                if k.endswith('_max') and v['n']!=v['both_finite']:assert not r[k]
                else:equal(r[k],t/(v['n']*Q*10**9))
            else:assert int(r[k])==t
    assert audit==get('readout/contrast.gz')['counts']
    rank={k['subset']:k for k in tab('RANK.csv')}
    rr=next(z for z in tab('CHOICES.csv')if z['name']=='static'and z['filter']=='all')
    assert (rr['win'],rr['lose'],rr['changed'])==(rank['all']['hurt'],rank['all']['favored'],rank['switch']['n'])
    save('qa/control.json',dict(counts=audit,prices=quote,matching=len(matched)));print(audit)
def continued():
    pins()
    from deviate import records
    from policy7 import forward
    z=records();result=defaultdict(lambda:[0]*512);seen=set();c=Counter();allkeys=set()
    for j,item in enumerate(z):
        data=get(f'ones/data/{j}.gz')
        ix=item['ix'];h=item['h'];r,qs=read('panel',ix);q=qs[h]
        assert q['s'] and sha(raw([r['entry'],q['s']]))==item['sig']
        alts=get(f"contrast/{item['i']}.gz")['quotes'][item['sig']]
        for u,g in enumerate(data['groups']):
            key=number('regret1','one-observation',ix,h,u)
            assert item['keys'][u]==key and key not in allkeys
            allkeys.add(key)
            for m,seq in zip(g,data['paths'],strict=True):
                assert m['B'][0][1] and m['X'][0][:2]==seq
                assert sum(s[3]for s in m.get('T',[]))+m['X'][0][2]==m['B'][0][0]
                c.update(moves=seq[1]+sum(t[2]for t in m.get('T',[])),plays=1)
        assert data['paths'][0]==[q['path'],q['l']]
        for label,action in item['alts'].items():
            if label=='static':assert action==min(q['a'],key=lambda v:v[8])[19:21]
            else:
                alt=alts[label[1:]]
                assert [alt['path'],alt['l']]==action
            m=data['paths'].index(action)
            gain=sum(g[0]['B'][0][0]-g[m]['B'][0][0]for g in data['groups'])
            for group in ('all_changes','first','entry','from_turn2'):
                if group=='entry'and h!=0:continue
                if group=='from_turn2'and not any(t['turn']for t in qs[:h]):continue
                a=label,group,ix
                if a in seen and group!='all_changes':continue
                seen.add(a);result[label,group][ix]+=gain
    for t in tab('ONCE.csv'):
        v=result[t['policy'],t['group']]
        assert sum(v)==int(t['total'])
        bootstrap([sum(v[i::128])/16 for i in range(128)],t)
    assert c==get('ones/counts.json')
    d=Counter();detail=tab('DUAL.csv')
    for ix in range(512):
        game=get(f'bridge/games/{ix}.gz');ref=read('panel',ix)[0]
        assert game['key']==ref['key'];v=game['game'];h=game['h'];b=ref['v']
        assert old.tape(b)[:h]==old.tape(v)[:h]and old.check(v)
        d.update(games=1,switch=h is not None,paid=b['B'][0][0]-v['B'][0][0],doses=sum(u in DRINK for u in flat(v))-sum(u in DRINK for u in flat(b)))
        if h==None:continue
        cert=get(f'bridge/confirmed/{ix}.gz');w=cert['proof'];p=cert['old']
        assert forward(p)==cert['visits']
        item=next(v for v in detail if int(v['ix'])==ix)
        assert F(item['witness'])==F(w['value'])and F(item['strict'])==F(w['guarantee'])>0
        assert p['info']['old']==item['old'] and F(p['info']['unresolved'])==F(item['tail'])
    assert d==get('bridge/cold.json') and d['switch']==len(detail)
    print(c,d);save('qa/once.json',dict(counts=c,dual=d,keys=len(allkeys)))
if __name__=='__main__':
    for op in sys.argv[1:]:globals()[op]()
