"""Native projection of singleton upgrades with independently retrieved card prints."""
from shrink2 import *
import copy
KEYS=[2,4,23,28,47]
def print_view(g,s):
    if not getattr(g,'singletons',None):return g
    mask=s[384];assert 128<=mask<160
    child=copy.copy(g);child.tags=g.tags.copy();child.data=g.data.copy();child.names=g.names.copy()
    for i,(j,val,title) in enumerate(g.singletons):
        if mask&(1<<i):
            child.data[j]=val;child.names[j]=title;child.tags[j]=val[:2]
    return child
@lru_cache(1)
def ready47():
    ready46();w=register()
    prev=w.project8;old=w.compare8
    def view(g,s,b):return prev(print_view(g,s),s,b)
    def compare(g,s,u,f):return old(print_view(g,s),s,u,f)
    w.project8=w.check.project=w.wire7.project7=view
    w.compare8=compare
def bind47(f):
    ready47();w=register()
    b=f['board'];p=b['potions']
    assert p==['BlessingOfTheForge'] and w.math5.POT_CODE[p[0]]==42
    g=w.Game8(dict(f,board=dict(b,potions=[])))
    assert g.enemy==122 and g.tags==[(0,0),(0,1),(1,0),(1,1),(2,0),(3,0),(4,0),(23,0),(26,0),(28,0),(47,0),(130,0)]
    assert not(g.razor or g.sale or g.gen or g.pp or g.touch or g.variants or g.marks)
    assert set(g.rel)<={'BurningBlood','NeowsTalisman','Lantern','Wuppy','Planisphere'}
    assert all(g.count[k]==1 for k in KEYS)
    g.singletons=[];g.manual_piles=True
    for k,h in zip(KEYS+[26],[10,42,7,0,20,9],strict=True):
        j=g.tags.index((k,0));name=g.names[j];up=w.printed8()[name]
        value=w.math5.val(up)
        assert value==(k,1,g.data[j][2],h,g.data[j][4],g.data[j][5])and not w.marker(up)
        if k!=26:g.singletons.append((j,value,name+'+'))
        else:
            assert int(up['tags'][9:-1])&1 and g.count[26]>1
            i=len(g.tags);g.data.append(value);g.tags.append(value[:2]);g.names.append(name+'+')
            g.x[42+i//8]|=1<<(i%8);g.code.extend(value);g.code[1]+=1
    assert g.x[26]==0 and not any(g.x[377:]);g.x[26]=42;g.x[381]=128
    g.original_pots=tuple(p)
    g.init=(*g.init[:3],*g.x)
    return begin(f,lambda f:g)
def trigger(tag='v44'):
    ready47();r=fresh(NAT)['36_4'];p=r['prefix']
    with closing(Life())as pr,observe(tag)as u:
        head=dict(seed=p['seed'],prefix=p['prefix'],init=True)
        from match8 import open_live
        f=open_live(pr,head);w=register()
        g=bind47(f);s=g.init
        action=w.compare8(g,s,u,f)[82];second=pr(**head,actions=[action],history=True)[1]
        z,fee,n,d=w.edge8(g,s,82,u,s[123],second)
        assert fee==0 and n==d and z[384]!=128
        w.compare8(g,z,u,second)
        print(g.tags,z[384],[(c['kind'],c['level'])for c in second['board']['hand']])
        save(f'{tag}/opening47.gz',dict(game=g.code,previous=s,after=z,action=action,receipt=second))
def run(tag='v44',dst='trace47'):
    ready47()
    rerun(tag,dst,['36_4'],bind47,script='tempered')
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
