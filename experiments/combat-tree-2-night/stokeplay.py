"""One non-upgraded Stoke, at most four generated cards with replacement."""
from acidplay import *
BLOCK=SKIP|{17}
@lru_cache(None)
def suit():
    return [k for c in SERIES for k in book()['groups'][c]]
def reveal(s):
    return [suit()[k-1]for k in s[381:385]if k]
def actual(w,g,s):
    if not s[381]:return g
    t=copy.copy(g);t.count=g.count.copy()
    for name in reveal(s):
        v=w.math5.val(book()['table'][name]);i=v[0]
        if i not in BLOCK:t.count[i]+=1
        if v[:2]not in t.tags:
            t.tags=t.tags+[v[:2]];t.names=t.names+[name];t.data=t.data+[v]
        else:assert v in t.data
    return t
def first(g):
    return 1+4*g.tags.index((249,0))
def index(cards):
    assert 1<=len(cards)<=4
    z=0
    for v in cards:
        name=v['kind'];ref=book()['table'][name]
        assert v['cost_modifiers']==[] or name=='Stomp'
        for k in ('base_cost','level','card_type','target','damage','block'):
            assert ref[k]==v[k],(name,k,ref[k],v[k])
        z=z*78+suit().index(name)
    return z
@lru_cache(1)
def load():
    w=ready();original=w.project8
    def view(g,s,b):
        return original(actual(w,g,s),s,b)
    def legal(g,s,u,f):
        b=f['board'];view(g,s,b)
        t=actual(w,g,s);loc=[]
        for i,text in enumerate(f['detail']):
            if text.startswith('PlayCard'):
                card=b['hand'][int(re.findall(r'\d+',text)[0])]
                name=card['kind'];kind=w.math5.KINDS.index(name)
                if s[381]and kind in BLOCK or kind==249 and len(b['hand'])>5:continue
            loc.append(i)
        v={a:loc[i]for a,i in w.wire6.menu(t,dict(f,detail=[f['detail'][i]for i in loc])).items()}
        mat=u.menu(g,s)
        assert sorted(v)==mat,(sorted(v),mat,s[381:385],f['detail'])
        return v
    def edge(g,s,a,u,hp,nf):
        if a==first(g)and (s[0]>>(8*((a-1)//4))&255) and sum(s[0].to_bytes(16,'little'))>1:
            b=nf['board'];cards=b['hand'];k=index(cards)
            n,*t=map(int,u.call(g,'stoke',s,a,k));t=tuple(t)
            assert 1<=n==len(cards)==sum(s[0].to_bytes(16,'little'))-1<=4
            assert not nf['paid']and len(t)==387 and hp==t[123] and reveal(t)==[c['kind']for c in cards]
            assert t[78]==s[78]+n
            view(g,t,b)
            return t,0,1,78**n
        return project_step(w,g,s,a,u,hp,nf)
    w.project8=view;w.compare8=legal;w.edge8=edge;ferryhard.visible=edge
    return w
def bind(f):
    w=load();w.wire7.bind7();b=f['board']
    g=w.Game8(f)
    assert len(suit())==len(set(suit()))==78
    assert g.count[249]==1 and (249,0)in g.tags
    assert 0<g.code[1]==len(g.data)<=12 and g.strikes<=15
    assert not b['exhaust']and b['turn']==1
    assert g.enemy in (4,7,100,101,103,104,106,107,119)
    assert {i for i,_ in g.tags}<={0,1,2,3,4,5,6,7,11,12,13,14,18,19,25,26,27,29,35,38,39,41,43,47,56,249}
    assert set(g.rel)<={'BurningBlood','ArcaneScroll','NewLeaf','Shuriken','SparklingRouge','Whetstone'}
    assert set(b['potions'])<={'FirePotion','DexterityPotion','EnergyPotion'}
    assert not(g.sale or g.tangled or g.razor or g.gen or g.pp or g.touch or g.marks or g.variants)
    assert not any(g.x[374:])
    g.maxhp=b['max_hp'];g.x[120:122]=[b['hp'],g.maxhp]
    g.x[37]=g.x[75]=g.x[80]=g.x[132]=1;g.x[377]=196
    g.init=(*g.init[:3],*g.x)
    return g
def sample():
    return {r['rank']:dict(r,key=r['rank'])for r in extend.manifest(['card.Stoke'])}
def screening():
    v=[];load()
    for k,r in sample().items():
        try:g=bind(r['frame']);v.append(k)
        except Exception as e:print(k,exc(e))
    print(len(v),','.join(v))
def engines():
    return dict(Leaf=land(3,0,0),Tree=land(3,36000),Dense=replace(land(3,54000),por=131072303),Long=land(3,115000))
def run(tag='v59',dst='stove1',keys='2385,2393,21041',arms='Tree'):
    w=load();xs=sample();grid={a:engines()[a]for a in arms.split(',')}
    keep(dst+'/plan.json',dict(tag=tag,keys=keys,arms={k:asdict(q)for k,q in grid.items()},script=pin(HOME/'stokeplay.py')))
    for j,k in enumerate(keys.split(',')):
        order=list(grid);i=j%len(order)
        for a in order[i:]+order[:i]:
            guard();name=dst+'/'+k+'-'+a+'.gz'
            if (OUT/name).exists():continue
            with service(tag)as h,observe(tag)as u,closing(Life())as pr:
                r=xs[k];v=live(h,pr,u,tag,r,a,grid[a],entry=bind)
                save(name,v)
                g=bind(r['frame'])
                print(k,a,v.get('paid'),v.get('won'),round(v['whole']/1e6),[t.get('den')for t in v.get('steps',[])if t['a']==first(g)],flush=True)
                if not v['ok']:print(v.get('trace','?')[-600:],flush=True)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
