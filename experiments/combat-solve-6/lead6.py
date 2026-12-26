from ctx6 import *
import access
def parent6():
    v=read(Z/'pre.json')
    assert v['config']==CONFIG and v['head']==BASE
    auth4();setup('prod')
    for k,h in v['inputs'].items():assert hashfile(W/k)==h,k
    return parent()
def relevant():
    z=read(Z5/'quotes/b1-all.gz');out=[]
    for r,q in zip(parent6(),z,strict=True):
        b=set(q['domain']['blocks'])
        if b and b<={'generation.attack','potion.AttackPotion','pair.codec'}:out.append(r)
    return out
def samples():
    # Isolated diagnostic fixtures, never real games. Sample until every target
    # has been seen in each arm or the existing diagnostic bank is exhausted.
    p=Probe('g3')
    seeds=domain('diagnostic')
    print('bank',len(seeds),case(seeds[0],7,[]))
    counts=Counter();seen={};menus=[];samples=[]
    try:
        for j,sd in enumerate(seeds[:1500]):
            for source in ['blade','potion']:
                if counts[source]==33:continue
                inp=case(sd,7,[]if source=='potion'else ['InfernalBlade'+'+'*(j%2)])
                if source=='potion':inp['control']['potions']=['AttackPotion']
                f,=p(**inp);h=f['board']['hand']
                acts=[i for i,r in enumerate(f['detail'])if (r.startswith('DrinkPotion')if source=='potion'else r.startswith('PlayCard')and h[int(re.findall(r'\d+',r)[0])]['kind']=='InfernalBlade')]
                if not acts:continue
                idx,=acts;y,=p(actions=[idx]);b=y['board'];choice=b['choice']
                if source=='potion':
                    assert choice['kind']=='AddGeneratedFreeToHand' and choice['skip']
                    names=[t[0]for t in choice['options']]
                    assert len(names)==len(set(names))==3
                    menus.append(names)
                    pick=next((n for n,name in enumerate(names)if (source,name)not in seen),0)
                    z,=p(actions=[pick]);card=z['board']['hand'][-1]
                    assert card['kind']==names[pick]
                else:
                    assert not choice
                    card=b['hand'][-1];pick=None
                name=card['kind'];key=source,name
                if key in seen:continue
                seen[key]=card;counts[source]+=1
                samples.append(dict(inp=inp,idx=idx,pick=pick,source=source,name=name,hand=card,public=sha(raw(f)),reveal=sha(raw(y))))
            if len(seen)==66:break
    finally:p.close()
    print('samples',len(samples),counts,'menus',len(menus))
    known=read(J/'generated/offers/AttackPotion.gz')['cards']
    for key,c in seen.items():
        assert math5.val(c)==math5.val(known[key[1]]) and c['level']==0
    return dict(arms=samples,menus=menus)
def pilot():
    sub=relevant();q=read(Z5/'quotes/b1-all.gz')
    print('relics',Counter(x for r in sub for x in r['rels']))
    old=[r for r in panel()if r['case']in ('S22','S35')]
    data=actual(old)
    u=New('b1')
    bench=[]
    try:
        for r in old:
            g=BoundGame(data[r['entry']]['f']);s=g.init
            for _ in range(3):
                a=u.menu(g,s)[0];res=u.call(g,'bench',s,a,10000)
                v,m=u.plan(g,s,1);bench.append([r['case'],a,res,v['ns'],v['edges']])
    finally:u.close()
    print(bench)
    save('lead.gz',dict(at=now(),bench=bench,**samples()))
if __name__=='__main__':pilot()
