"""An optional generated attack at any public action boundary. Model the
pre-offer prefix once. Transport each equivalence class to the dictionary of
the actual chosen attack, without guessing which identity will be offered."""
from choose5 import *
from functools import lru_cache
import compare5 as cmp
OFFER=94
PASS=95
KIND='AttackPotion'
@lru_cache(None)
def catalog():return static_cards(KIND)
def strip(f):
    b=f['board'];pots=b['potions']
    if KIND not in pots:return f,{}
    at=pots.index(KIND);slot=at # Native menu uses the dense view even after a physical slot becomes empty.
    assert pots in [[KIND],['EnergyPotion',KIND]]
    specials={};lines=[]
    for j,a in enumerate(f.get('detail',[])):
        if 'potion_slot: '+str(slot)in a:
            specials[OFFER if 'DrinkPotion'in a else PASS]=j
        else:lines.append((j,a))
    return dict(f,board=dict(b,potions=pots[:at],potion_slots=b['potion_slots'][:at]),detail=[v for i,v in lines]),specials
class Delayed:
    def __init__(self,root):
        self.root=strip(root)[0]
        b=root['board'];assert KIND in b['potions']
        self.host=g=Game(self.root)
        assert g.enemy in (0,4,7,100,111,124) and set(g.count)<={0,1,2,3,5,11,12,13,15,26,28}
        assert not g.razor and not any(g.x[j]for j in [23,24,27,38,73,77,108])
        self.hp=g.maxhp=b['max_hp']
        base=list(g.init)
        for i in [37,75,80,132]:base[3+i]=1
        self.start=tuple(base)
        self.prepared={}
    def cast(self,s,name):
        if name=='Skip':return self.host,s
        a=self.host
        assert not s[3+24] and not s[3+23] and not s[3+38]
        if name not in self.prepared:
            card=catalog()[name]
            f=public(self.root,card)
            g=Game(f);g.maxhp=self.hp
            slots=[g.tags.index(c)for c in a.tags]
            self.prepared[name]=g,slots,g.slot(card)
        g,slots,k=self.prepared[name]
        def move(b):return sum((b>>(8*j)&255)<<(8*v)for j,v in enumerate(slots))
        h,b,r=map(move,s[:3]);x=list(s[3:])
        x[42:44]=g.x[42:44];x[38]=g.x[38] # X-cost effects have no free tag.
        assert x[38]==k+1 or name=='Whirlwind' and not x[38]
        for i in [37,75,80,132]:
            if not g.x[i]:x[i]=0 # Once disclosed, discard unused latent history.
        assert sum((h>>(8*j))&255 for j in range(len(g.tags)))<10
        return g,(h+(1<<(k*8)),b,r,*x)
    def moves(self,s,f,m):
        view,special=strip(f)
        rest=[i for i in range(len(f['detail']))if i not in special.values()]
        native=cmp.compare(self.host,s,m,view)
        assert set(special)=={OFFER,PASS}
        return {**{a:rest[i]for a,i in native.items()},**special}
def choose_now(u,s,m,names):
    scores={}
    for name in ['Skip',*names]:
        g,x=u.cast(s,name)
        q=m.solve(g,x,1,3,2000000,220000)
        scores[name]=dict(v=q.get('v',100000),stop=q.get('stop'),nodes=q.get('nodes'))
    return min(scores,key=lambda k:(scores[k]['v'],k=='Skip',k)),scores
def loop(lab,m,inp,tape,select,answer):
    f,=lab(**inp);u=Delayed(f);g=u.host;s=u.start;ready=True;result=[];hp=f['board']['hp'];loss=0
    while s is not None:
        v=u.moves(s,f,m)if ready else cmp.compare(g,s,m,f)
        a,q=select(g,s,m,sorted(v),len(tape),f['board']['turn'])
        assert a in v and len(tape)<180
        tape.append(v[a])
        j=dict(public=sha(raw(f)),key=sha(raw(g.code)),state=[str(x)for x in s],action=a,quote=q,turn=f['board']['turn'],label={94:'offer',95:'pass'}.get(a)or g.label(a))
        nf,=lab(actions=[v[a]])
        if a in (OFFER,PASS):
            assert ready
            ready=False
            if a==OFFER:
                assert not nf['paid']
                c=nf['board']['choice'];assert c['kind']=='AddGeneratedFreeToHand'and c['skip']
                names=[row[0]for row in c['options']]
                assert len(names)==len(set(names))==3 and set(names)<=set(catalog())
                assert nf['detail']==['CombatResolveChoice { option: Some('+str(i)+') }'for i in range(3)]+['CombatResolveChoice { option: None }']
                pick,scores=answer(u,s,m,names)
                i=3 if pick=='Skip'else names.index(pick)
                tape.append(i)
                j.update(options=names,pick=pick,scores=scores,seen=sha(raw(nf)))
                nf,=lab(actions=[i])
                g,s=u.cast(s,pick)
            assert not nf['paid'] and nf['board']['hp']==hp
            cmp.project(g,s,nf['board'])
        else:
            y=strip(nf)[0]if ready and 'board'in nf else nf
            s,price,w,d=cmp.audit_edge(g,s,a,m,hp,y)
            hp-=price;loss+=price
            j.update(price=price,num=w,den=d)
        result.append(j);f=nf
    return dict(states=result,tape=tape,loss=loss,dead=int(not hp),terminal=sha(raw(f)))
def sample(i,sd):
    if i%13==0:return prefix((18642,30178)[i%2])
    enc=[IDS[17],IDS[13],IDS[7],IDS[4],IDS[0],'FUZZY_WURM_CRAWLER_WEAK'][i%6]
    rich=i%2!=0
    ctrl=dict(enc=enc,add=[['PerfectedStrike',1],['SetupStrikeCard',0],['RageCard',1],['IronWave',0]]if rich else [['EvilEye',0],['TwinStrike',0],['Dismantle',0]],
        relics=['Anchor']if rich else [],potions=(['EnergyPotion']if rich else [])+[KIND])
    return dict(seed=seed(sd,0,0),init=True,control=ctrl)
def test(ver,tag,n,off):
    seq=iter(itertools.islice(masters('development'),off,None));p=Probe('g3');m=Machine(ver);r=random.Random(152012)
    bad=Counter();counts=Counter();when=Counter();moves=0
    for i in range(n):
        inp=sample(i,next(seq));tape=[]
        jgoal=[1,2,3,4,5][i//3%5]
        def select(g,s,m,v,j,t):
            if OFFER in v:
                if i%61==0:return PASS,{}
                if t>=jgoal and (len(v)==3 or r.random()<0.55):return OFFER,{}
                keep=[q for q in v if q not in [PASS,OFFER]]
                return r.choice(keep),{}
            free=[q for q in v if 88<=q<=90]
            return r.choice(free if free and i%4 else v),{}
        def answer(u,s,m,names):
            name=min(names,key=lambda k:counts[k])if i%37 else 'Skip'
            counts[name]+=1
            return name,{}
        try:
            row=loop(p,m,inp,tape,select,answer)
            moves+=len(tape)
            for t in row['states']:
                if 'pick'in t:when[t['turn']]+=1
            saved=dict(ok=True,loss=row['loss'],hash=sha(raw(row)))
        except (ValueError,AssertionError,KeyError,IndexError,AttributeError,TypeError,OverflowError):
            q=traceback.extract_tb(sys.exc_info()[2])[-1];k=q.name+'/'+str(q.lineno);bad[k]+=1
            saved=dict(ok=False,error=traceback.format_exc()[-1600:])
            if sum(bad.values())<8:print('failure',i,k,flush=True)
        store(f'delayed/{tag}/{i:05}.gz',dict(inp=inp,tape=tape,**saved))
        if i%250==0:print(i,sum(bad.values()),moves,now(),flush=True)
    m.close();p.close()
    print(n,moves,bad,len(counts),when,now())
    store(f'delayed/{tag}.json',dict(at=now(),ver=ver,n=n,moves=moves,bad=bad,picks=counts,turns=when))
if __name__=='__main__':
    if sys.argv[1]=='test':test(*sys.argv[2:4],*map(int,sys.argv[4:]))
