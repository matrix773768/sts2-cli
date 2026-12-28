"""Second free attack for the single-enemy Matriarch. Isolated adapter and preflight."""
from dock2 import *
from hardships import begin
import copy,re
from life8 import Life
from match8 import open_live
def dual(f):
    w=projector();w.bind8()
    g=begin(f)
    assert g.enemy==204 and g.gen and not(g.pp or g.variants or g.marks or g.tangled or g.razor)
    allow={0,1,2,3,11,14,23,26,76}
    assert {t[0]for t in g.data}<=allow and g.count[76]==2
    assert sum(1 for c in f['deck']if c['kind']=='InfernalBlade')==2
    assert set(g.rel)<={'BurningBlood','Pomander','ReptileTrinket','EternalFeather'}
    assert set(f['board']['potions'])<={'RegenPotion'}
    assert 1<=len(g.data)<=12 and g.strikes<16 and not any(g.x[381:])
    assert not any(g.x[136:139]) and not g.x[38] and not g.x[336]
    g.x[381]=16*len(g.data)+g.strikes;g.x[336]=1
    g.init=(*g.init[:3],*g.x)
    return g
def view(w,g,s):
    v=copy.copy(g);v.names=g.names.copy();v.data=g.data.copy();v.tags=g.tags.copy()
    v.count=g.count.copy();v.gen=False
    pool=w.wire6.catalog()
    for ticket in [s[139],s[385]]:
        if ticket:
            assert 1<=ticket<=33
            name=list(pool)[ticket-1];c=pool[name]
            v.count[c[0]]+=1
            if c not in v.data:
                for _ in range(1+(c[0]==17)):
                    v.data.append(c);v.tags.append(c[:2]);v.names.append(name)
    assert len(v.data)<=16
    v.multi_growth=v.count[17]>0
    return v
def projected(w,g,s,nf):
    z=view(w,g,s)
    t=list(s);assert not t[144];t[144]=t[386]
    b=nf['board']
    assert b['hp']==s[123]
    for x in [s[139],s[385]]:
        if x:assert list(w.wire6.catalog())[x-1]in z.names
    try:w.project8(z,tuple(t),b)
    except (ValueError,IndexError,KeyError)as e:raise AssertionError(str(e))from e
    return z
def compare(w,g,s,nf,u):
    z=projected(w,g,s,nf)
    v=w.wire6.menu(z,nf)
    # Record a second free action only if the price or print differs.
    v.pop(88,None)
    for j,detail in enumerate(nf['detail']):
        if not detail.startswith('PlayCard'):continue
        ind=list(map(int,re.findall(r'\d+',detail)))
        assert len(ind)<2 or ind[1]==0
        c=nf['board']['hand'][ind[0]]
        if [0,13] in c['cost_modifiers']:
            assert c['cost']==0
            k=1+z.slot(c);assert k in (s[41],s[386])
            v.setdefault(88 if k==s[41]else 93,j)
        elif c['kind']=='InfernalBlade':
            v.setdefault(1+4*z.slot(c),j)
    physical=u.menu(g,s)
    assert sorted(v)==physical,(v,physical,nf['detail'],s[41],s[139],s[385],s[386])
    return v
def advance(w,g,s,a,nf,u):
    c,d,turn,total,ys=u.step(g,s,a)
    assert sum(mass for mass,_ in ys)==total
    payment=sum(max(0,x-y)for x,y in nf['paid'])
    matches=Counter();issues=[]
    board=nf.get('board')
    for mass,z in ys:
        if c-128*int(not z[123])!=payment:continue
        if not board:
            if z[0+3]and z[123]:continue
            if (min(z[123]+6,z[124]) if z[123]else 0)==nf['settled']:matches[None]+=mass
            continue
        if board['hp']!=z[123]:continue
        try:
            b=view(w,g,z)
            if b.multi_growth:
                b.growth={(0,z[323+i]):i for i,(k,_)in enumerate(b.tags)if k==17 and (z[0]|z[1]|z[2])>>(8*i)&255}
            if b.bin(board['hand'])!=z[0]:continue
            projected(w,g,z,nf)
        except (AssertionError,KeyError,ValueError,IndexError)as e:
            if z[0] and len(issues)<1:issues.append(repr(e)[:240])
            continue
        matches[z]+=mass
    assert len(matches)==1,(c,payment,total,len(matches),s[139],s[385],issues)
    (v,n),=matches.items()
    return v,payment,n,total
def lock():
    k='31_5';row=fresh()[k]
    return dict(key=k,donor=row['donor'],public=row['public'],earlier=pin(OUT/f'across/{k}-Tree.gz'))
def run(tag='v36',arm='Tree',dst='twin'):
    w=projector()
    family=fresh();k='31_5';r=family[k]
    cfg={'Tree':land(3),'Power':land(8),'Leaf':land(3,0,0),'Long':land(8,108000,7)}[arm]
    keep(dst+f'/lock-{tag}-{arm}.json',dict(lock(),tag=tag,source=pin(HOME/'twofree.py'),profile=asdict(cfg),
                           engine=pin(executable(tag)),driver=pin(OUT/tag/'service.exe')))
    steps=[];calls=[];v=dict(key=k,ok=False,arm=arm,steps=steps,calls=calls)
    with observe(tag)as u,service(tag)as host,closing(Life())as pr:
        start=stamp()
        try:
            p=r['prefix'];f=open_live(pr,dict(seed=p['seed'],prefix=p['prefix'],init=True))
            assert {name:f[name]for name in r['frame']}==r['frame']
            g=dual(f);s=g.init;hand=dict(code=g.code,state=g.init)
            v.update(facts={j:a for j,a in f.items()if j not in r['frame']},initial=hand)
            paid=0
            for _ in range(128):
                menu=compare(w,g,s,f,u)
                v['bound']=True
                at=now();q=quote2(host,hand,cfg,160,s);d=decode(q)
                calls.append(dict(index=len(steps),d=d,offers=q['F'],M=q['M'],B2=q['B2'],wall=now()-at))
                due=0;acts=list(d['word'].to_bytes(d['length'],'little'))
                for i,a in enumerate(acts):
                    if i:menu=compare(w,g,s,f,u)
                    t=menu[a];row=dict(index=t,s=s,a=a,choices=sorted(menu),turn=f['board']['turn'],detail=f['detail'][t])
                    steps.append(row)
                    nf,=pr(actions=[t]);row['frame']=nf
                    z,c,n,den=advance(w,g,s,a,nf,u)
                    row.update(paid=c,num=n,den=den)
                    assert 0<n<=den
                    due+=c;paid+=c
                    if z is None:assert i+1==len(acts)
                    s=z;f=nf
                assert due+128*int(s is None and not f['settled'])==d['fee'],(due,d['fee'])
                if s is None:
                    v.update(won=bool(f['settled']),paid=paid,settled=f['settled'],ok=True)
                    break
            assert v['ok']
        except (Exception,):
            v['error']=traceback.format_exc()[-1500:]
            raise
        finally:
            watch=duration(start,stamp());v.update(whole=watch['wall'],cpu=watch['cpu'])
            save(f'{dst}/{tag}-{k}-{arm}.gz',v)
            print(arm,v['ok'],v.get('paid'),v.get('won'),len(steps),round(v['whole']/1e6),sorted({(q['s'][139],q['s'][385])for q in steps}),flush=True)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
