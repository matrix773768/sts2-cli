"""Orobic Acid on ordinary DEV starts, finite HP, never binds a future ticket."""
from scatplay import *
import extend
from badlands import land
ACID='OrobicAcid'
SKIP={42,69,70,75,77,80,83,84,85,100,101,102,123,124,125,126,49,65,37,
      127,128,129,98,99,51,40,76,94,95,249}
SERIES=('Attack','Skill','Power')
@lru_cache(1)
def book():
    v=get(LOG/'combat-optimal-5/run01/generated/oa1/catalog.gz')
    assert [len(v['groups'][c])for c in SERIES]==[33,27,18]
    assert len(v['table'])==78
    return v
def names(s):
    return tuple(book()['groups'][q][i-1] for q,i in zip(SERIES,s[381:384],strict=True))
def ticket(cards):
    z=0
    for c,v in zip(SERIES,cards,strict=True):
        assert c==v['card_type']
        q=book()['groups'][c];z=z*len(q)+q.index(v['kind'])
        ref=book()['table'][v['kind']]
        for key in ('base_cost','level','card_type','target','cost_modifiers','damage','block'):
            assert v[key]==ref[key],(v['kind'],key)
    return z
def child(w,g,s):
    if not s[381]or getattr(g,"bound56",False):return g
    t=copy.copy(g);t.bound56=True;t.count=Counter(g.count)
    for k in names(s):
        v=w.math5.val(book()['table'][k]);t.count[v[0]]+=int(v[0]not in SKIP)
        if v[:2]not in t.tags:
            t.tags=t.tags+[v[:2]];t.names=t.names+[k];t.data=t.data+[v]
        else:assert v in t.data
    return t
def rank(w,g,s,a,u,hp,nf):
    if a==82:
        assert s[29]==53 and not s[381] and not nf['paid']
        b=nf['board'];k=ticket(b['hand'][-3:])
        z=tuple(map(int,u.call(g,'acid',s,a,k)))
        assert len(z)==387 and z[123]==hp and names(z)==tuple(v['kind']for v in b['hand'][-3:])
        w.project8(g,z,b)
        return z,0,1,16038
    if a==0 and s[185]:return w.billed(child(w,g,s),s,a,u,hp,nf)
    return project_step(w,g,s,a,u,hp,nf)
def refused(w,c,s):
    k=w.math5.KINDS.index(c["kind"])
    return bool(s[381]and(k in SKIP or (k==17 and s[381]==22)))
@lru_cache(1)
def setup56():
    w=ready()
    project=w.project8
    def view(g,s,b):
        t=child(w,g,s)
        if s[381]:
            cards=w.math5.keys(b)+b['top']+b['play']+b['exhaust']
            if t.count[17]>1:
                assert not s[28] and all(not dict(c['variables']).get('RampageDamage',0)for c in cards if c['kind']=='Rampage')
                t.count[17]=0
            for j,k in zip((41,144,145),names(s),strict=True):
                if s[j]:
                    assert any(c['kind']==k and t.slot(c)+1==s[j] and [0,13]in c['cost_modifiers']for c in b['hand'])
        return project(t,s,b)
    def legal(g,s,u,f):
        b=f['board'];view(g,s,b);t=child(w,g,s)
        loc=[];free=[]
        for i,text in enumerate(f['detail']):
            if text.startswith('DrinkPotion')and(len(b['hand'])>7 or s[28]):continue
            if text.startswith('PlayCard'):
                c=b['hand'][int(re.findall(r'\d+',text)[0])]
                if refused(w,c,s):continue
                # Choose the free copy first if the native menu also has a
                # paid skill of the same print. No claim of dominance.
                if [0,13]in c['cost_modifiers']:free.append(i);continue
            loc.append(i)
        order=free+loc
        v={a:order[i]for a,i in w.wire6.menu(t,dict(f,detail=[f['detail'][i]for i in order])).items()}
        mat=u.menu(g,s)
        assert sorted(v)==mat,(sorted(v),mat,s[381:384],f['detail'])
        return v
    def edge(g,s,a,u,hp,nf):return rank(w,g,s,a,u,hp,nf)
    w.project8=view;w.compare8=legal;w.edge8=edge;ferryhard.visible=edge
    return w
def admit(f):
    w=setup56();w.wire7.bind7()
    w.ITEMS8[ACID]=53;w.math5.POT_CODE[ACID]=53;w.math5.SINGLE[53]=ACID
    b=f['board'];assert b['potions']==[ACID] and not b['exhaust']
    g=w.Game8(f)
    assert 0<g.code[1]==len(g.data)<=13 and g.strikes<=15 and g.x[26]==53
    assert g.enemy in (0,4,19,101,102,105,106)
    assert {i for i,_ in g.tags}<={0,1,2,3,5,6,7,11,12,13,14,17,18,19,25,29,38,41,43,73,113}
    assert not(g.sale or g.tangled or g.razor or g.gen or g.pp or g.touch or g.marks or g.variants)
    assert not any(g.x[374:])
    g.maxhp=b['max_hp'];g.x[120:122]=[b['hp'],g.maxhp]
    g.x[37]=g.x[75]=g.x[80]=g.x[132]=1
    g.x[377]=197;g.triple=True
    g.init=(*g.init[:3],*g.x)
    return g
def panel():
    return {r['rank']:dict(r,key=r['rank'])for r in extend.manifest(['potion.OrobicAcid'])}
def configs():
    return dict(Leaf=land(3,0,0),Open=land(3,0),Rotate=land(3,36000,mode=16),Tree=land(3,36000),Full=land(3,36000,g=0),Price=land(3,14000))
def run(tag='v56',dst='acid0',keys='32570',arms='Tree'):
    w=setup56();xs=panel()
    grid={a:configs()[a]for a in arms.split(',')}
    keep(dst+'/lock.json',dict(tag=tag,entries=keys,arms={k:asdict(q)for k,q in grid.items()},script=pin(HOME/'acidplay.py')))
    for k in keys.split(','):
        for a,cfg in grid.items():
            guard();name=dst+'/'+k+'-'+a+'.gz'
            if (OUT/name).exists():continue
            with service(tag)as h,observe(tag)as u,closing(Life())as pr:
                r=xs[k];v=live(h,pr,u,tag,r,a,cfg,entry=admit)
                save(name,v)
                print(k,a,v.get('paid'),v.get('won'),round(v['whole']/1e6),len(v.get('calls',[])),[i for i,q in enumerate(v.get('steps',[]))if q['a']==82],flush=True)
                if not v['ok']:print(v.get('trace','?')[-610:],flush=True)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
