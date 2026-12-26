"""Public-only adapter. Physical observations enter the audit, never plan()."""
from select7 import *
import wire6
def bind7():
    setup('prod')
    math5.KINDS[123:]=family[:4]+['BarricadeCard','Unmovable','JuggernautCard']
    math5.KINDS[100:103]=[None]*3
    math5.POT_CODE[PP]=29;math5.SINGLE[29]=PP
def canon(row):
    return (row[0]-27 if row[0]>=127 else row[0],*row[1:])
@lru_cache(None)
def powers7():
    cards=read(Z/'lead.gz')['rows']
    return {k:math5.val(cards[k]['card'])for _,_,k,*_ in pool()}
@lru_cache(None)
def levels7():return read(J/'generated/levels.gz')['v1']
class Game7(Game6):
    def __init__(self,f):
        bind7()
        b=f['board'];pots=b['potions'];names={c['kind']for c in f['deck']}
        self.pp=PP in pots
        if self.pp and len(pots)==2:
            self.gen=False
            Extended.__init__(self,dict(f,board=dict(b,potions=pots[:1])))
            self.x[158]=math5.POT_CODE[pots[1]]
        else:super().__init__(f)
        self.x.extend([0]*16)
        if self.pp or names.intersection(family):
            assert not self.razor and not self.gen
            self.views={}
            self.x[164]=int(self.pp or 'JugglingCard'in names)
            self.x[155]=int(self.pp or 'Unmovable'in names)
            if self.pp or 'AggressionCard'in names:
                for j,v in enumerate(self.data[:]):
                    if not v[3] or v[1]:continue
                    up=math5.val(levels7()[self.names[j]])
                    assert up[:2]==(v[0],1)
                    if up in self.data:continue
                    k=len(self.data)
                    if (self.x[42+j//8]>>(j%8))&1:self.x[42+k//8]|=1<<(k%8)
                    self.data.append(up);self.tags.append(up[:2]);self.names.append(self.names[j]+'+')
            if len(self.data)+self.pp>16:raise OverflowError('upgrade + dynamic slot')
            self.code=[self.enemy,len(self.data),self.strikes,*sum((list(canon(v))for v in self.data),[])]
        self.init=(*self.init[:3],*self.x)
        self.start=(*self.start[:3],*self.x)
def view7(g,s):
    if not getattr(g,'pp',False):return wire6.view(g,s)
    if s[27]==18 or not s[139]:return g
    i=s[139];key=i,s[140]
    if key not in g.views:
        assert 65<=i<=82
        name=list(powers7())[i-65];v=powers7()[name]
        b=copy.copy(g);b.count=Counter(g.count);b.count[v[0]]+=1
        b.overflow=bool(s[140])
        if b.overflow or v[:2]not in g.tags:
            b.tags=g.tags+[v[:2]];b.names=g.names+[name];b.data=g.data+[v]
        else:assert v in g.data
        g.views[key]=b
    return g.views[key]
def pids(b):
    c=b['choice']
    assert c['kind']=='AddGeneratedFreeToHand'and c['skip']and not c['picked']
    ids=[65+list(powers7()).index(v[0])for v in c['options']]
    assert len(ids)==len(set(ids))==3
    return ids
def project7(g,s,b):
    if len(s)==179:
        names=['Aggression','DarkEmbrace','Hellraiser','Juggling']
        assert all(dict(b['powers']).get(n,0)==s[163+i]for i,n in enumerate(names))
        b=dict(b,powers=[v for v in b['powers']if v[0]not in names])
    if not getattr(g,'pp',False):return wire6.project(g,s,b)
    if s[27]==18:
        assert b['choice'] and pids(b)==list(s[139:142])
        v=list(s);v[27]=0;v[139:142]=[0]*3
        return wire6.OLD_PROJECT(g,tuple(v),dict(b,choice=None))
    child=view7(g,s)
    if s[41]:
        assert any([0,13]in c['cost_modifiers']and c['cost']==0 and child.slot(c)+1==s[41]for c in b['hand'])
    try:wire6.OLD_PROJECT(child,s,b)
    except (ValueError,KeyError,IndexError)as e:raise AssertionError(str(e))from e
def compare7(g,s,m,f):
    if not getattr(g,'pp',False) and not any(s[163:167]):return wire6.compare(g,s,m,f)
    project7(g,s,f['board'])
    if s[27]==18:
        assert f['detail']==['CombatResolveChoice { option: Some('+str(j)+') }'for j in range(3)]+['CombatResolveChoice { option: None }']
        v={98+i:i for i in range(4)}
    else:v=wire6.menu(view7(g,s),f)
    mat=m.menu(g,s);assert sorted(v)==mat,(v,mat,f['detail'])
    return v
def ppdrink(s,a):return (a==82 and s[29]==29)or(a==87 and s[161]==29)
def edge7(g,s,a,m,hp,nf):
    if not ppdrink(s,a):return wire6.edge(g,s,a,m,hp,nf)
    b=nf['board'];o=pids(b)
    assert hp==b['hp']and not any(x!=y for x,y in nf['paid'])
    ticket,den,*state=map(int,m.call(g,'offer',s,a,*o))
    remain=list(range(65,83));k=0
    for i in o:k=k*len(remain)+remain.index(i);remain.remove(i)
    assert den==4896 and k==ticket
    project7(g,state,b)
    return tuple(state),0,1,den
check.project=project7;check.audit_edge=edge7;check.compare=compare7
class Unit7(Unit6):
    def __init__(self,tag,offset=0):
        self.ir=setup('prod');self.shift=offset
        root=Z/'build'/tag
        assert hashfile(root/'service.exe')==read(root/'meta.json')['binary']
        self.p=subprocess.Popen([root/'service.exe'],stdin=-1,stdout=-1)
        self.width=179;self.legacy=False;self.events=[]
    def plan(self,g,s,mode,width=4,picks=3):
        t=time.perf_counter_ns();data=self.call(g,'plan',s,mode,width,picks)
        q=dict(zip(Dual.plan.__globals__['COUNTS'],map(int,data[:15]),strict=True))
        q.update(self.extra,ns=time.perf_counter_ns()-t)
        self.p.stdin.write((math5.line(['uses',*g.code,*s])+'\n').encode());self.p.stdin.flush()
        z=self.p.stdout.readline();assert z
        pairs=iter(map(int,z.split()))
        q['uses']={math5.KINDS[i//2]+'+'*(i%2):n for i,n in zip(pairs,pairs,strict=True)}
        met=list(map(int,self.call(g,'meters',s)));assert len(met)==16
        self.events.append(met)
        if data[15]=='open':return q,[]
        word=int(data[15]);tail=list(map(int,data[20:]))
        assert len(tail)%self.width==0
        mass=[tuple(tail[j:j+self.width])for j in range(0,len(tail),self.width)]
        return dict(q,path=[word>>(8*i)&255 for i in range(int(data[16]))],value=data[17],unseen=int(data[18]),den=int(data[19])),mass
@contextmanager
def worker7(tag,offset=0):
    u=Unit7(tag,offset)
    try:yield u
    finally:
        if u.p.poll()is None:u.close()
def poolcheck(u,g):
    assert list(map(int,u.call(g,'power',g.init)))==[x for v in powers7().values()for x in canon(v)]
