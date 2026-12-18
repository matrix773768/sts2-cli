"""Independent reader. Does not import sampler or any optimization model."""
from diversity import *
import random,mmap,math
def noise(i,n):
    return random.Random(26121851*(2**40)+i*256+n)
def roles(n):
    x=['plain','iid','persistent','open']*(n//4)
    noise(n,5).shuffle(x)
    return x
class Reader:
    def __init__(self):
        cfg=read(Z/'bank.json')
        self.cards=cfg['cards'];self.groups=cfg['rules']['families']
        self.start=[next(i for i,x in enumerate(self.cards) if x['token']==name+'|0|') for name in
                ['StrikeIronclad']*5+['DefendIronclad']*4+['Bash','AscendersBane']]
        self.at={k:np.asarray(v) for k,v in load(cfg['lists']).items()}
        with open_pin(cfg['data']).open('rb') as f:self.raw=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
        self.facts=[[x[k] for k in ('name','level','ench','cost','base')]+[int(x['x'])] for x in self.cards]
        self.binary=open_pin(read(Z/'build/ready.json')['binary'])
    def menu(self,n):
        assert n==0 or self.raw[n-1]==10
        return orjson.loads(self.raw[n:self.raw.find(b'\n',n)])
    def roll(self,group):
        i=group['group'];events=group['events'];qs=[];lots=noise(i,2);ex=noise(i,3)
        floors=defaultdict(list);cnt=Counter()
        for at,pay,skip in events:
            menu=self.menu(at);uid,j,a,f,k,opt,can_skip,b,n=menu
            assert a in (1,2) and (1<=f<=16 if a==1 else 17<=f<=30) and f not in (9,24)
            assert not floors[a] or f>floors[a][-1]
            floors[a].append(f);cnt[a,k]+=1
            assert at==lots.choice(self.at[f'{f}/{k}'])
            assert pay==(ex.randint(11,19) if k==0 else 0)
            assert skip==(ex.random()<(0.10 if a==1 else 0.24) if k==0 else ex.random()>=.55 if k==2 else False)
            qs.append(menu)
        for a in (1,2):
            assert 7<=cnt[a,0]<=10 and 1<=cnt[a,1]<=2 and cnt[a,2]==2
        assert floors[1][-2:]==[15,16] and floors[2][-1]==30
        return qs
    def check(self,group,proposal,menus,policy=True):
        i=group['group'];mode=proposal['arm'];deck=list(self.start);funds=99
        counts=Counter();skips=spent=shops=smith=0;last=set();counter=Counter();snapshots=[]
        prefs=noise(i,4);fixed=prefs.choice(self.groups)
        assert proposal['theme']==(fixed if mode=='persistent' else None)
        assert len(proposal['ops'])==len(menus)==len(group['events'])
        for t,(ev,m,tx) in enumerate(zip(group['events'],menus,proposal['ops'])):
            _,income,pause=ev;uid,absolute,a,f,ty,opts,sk,b,j=m
            counter['steps']+=1
            choice,mask,before,debit,after,change=tx
            assert before==funds and after==before+income-debit and after>=0 and debit>=0,'gold'
            funds+=income
            if ty==2:
                possible={n:([c],0) for n,c in enumerate(deck) if self.cards[c]['up']!=None and self.cards[c]['level']==0}
                length=len(deck)
            else:
                possible={n:(xs,cost) for n,(xs,cost,on,flag) in enumerate(opts) if on and xs and cost<=funds}
                length=len(opts)
            assert mask==sum(2**j for j in possible),'mask'
            assert choice in possible or choice==-1 and sk,'invalid slot'
            if policy:
                u=noise(i,16+t);theme=prefs.choice(self.groups) if mode=='iid' else fixed if mode=='persistent' else None
                ranks={}
                for n in range(length):
                    v=u.random()
                    if (pause and sk) or n not in possible:continue
                    ids,p=possible[n]
                    vals=[]
                    for code in ids:
                        c=self.cards[code]
                        prior=c['prior'][a-1];copies=counts[c['name']]
                        vals.append(-.14*copies if mode=='open' else 2.4*prior-.28*copies+(1.7 if theme in c['tags'] else 0.0))
                    ranks[n]=sum(vals)/len(vals)-(0 if mode=='open' else p*.002)-.53*math.log(-math.log(max(v,1e-15)))
                assert choice==max(ranks,key=ranks.get,default=-1),'score'
            if choice<0:
                assert not debit and not change and (pause or not possible),'skip'
                skips+=int(ty==0)
            elif ty==2:
                assert not debit and len(change)==1 and change[0][0]==choice+1,'smith instance'
                old=deck[choice];new=change[0][1]
                assert new==self.cards[old]['up'] and self.cards[new]['level']==1 and self.cards[old]['name']==self.cards[new]['name']
                assert self.cards[new]['ench']==self.cards[old]['ench']
                assert choice+1 not in last,'repeated smith'
                last.add(choice+1);deck[choice]=new;smith+=1
            else:
                cards,cost=possible[choice]
                assert debit==cost and (ty!=1 or cost>0),'debit'
                assert [v[0] for v in change]==list(range(len(deck)+1,len(deck)+1+len(cards))),'uid'
                assert [v[1] for v in change]==cards,'card identity'
                deck.extend(cards);counts.update(self.cards[k]['name'] for k in cards)
                spent+=cost;shops+=int(ty==1)
            funds-=debit
            assert funds==after
            if f in (15,16,30):
                facts=[self.facts[v] for v in deck]
                hs=[hashlib.sha256(orjson.dumps(x)).hexdigest() for x in (sorted(facts),facts)]
                snapshots.append([a,f,t,funds,spent,shops,skips,smith,list(deck),*hs])
        assert snapshots==proposal['snaps'],'snapshot'
        assert len(snapshots)==3 and funds==99+sum(q[1] for q in group['events'])-spent
        return counter
    def gate(self,items):
        inp=b''.join(packed([s[0],s[3],s[8]])+b'\n' for s in items)
        out=subprocess.run([self.binary],input=inp,stdout=subprocess.PIPE,check=True).stdout.splitlines()
        assert len(out)==len(items)
        issues=[]
        for n,(s,line) in enumerate(zip(items,out)):
            if not line.startswith(b'ok '):
                issues.append([n,line.decode()]);continue
            assert all(0<=code<len(self.cards) for code in s[8])
            expected=f"ok {len(s[8])} {sum(self.cards[c]['up']!=None for c in s[8])}".encode()
            if line!=expected:issues.append([n,line.decode()])
        return issues,hashlib.sha256(b'\n'.join(out)).hexdigest()
def negative(reader,examples):
    import copy
    tests=set()
    def reject(label,group,r,m):
        try:reader.check(group,r,m,False)
        except AssertionError:tests.add(label);return
        raise ValueError(label)
    for g in examples:
        menus=reader.roll(g);r=g['proposals'][0]
        for t,tx in enumerate(r['ops']):
            if tx[0]<0:continue
            _,_,a,fl,typ,*_=menus[t]
            if typ==0:
                x=copy.deepcopy(r);x['ops'][t][1]^=1
                reject('mask',g,x,menus)
                x=copy.deepcopy(r);x['ops'][t][5][0][0]=1
                reject('duplicate_uid',g,x,menus)
                z=copy.deepcopy(menus);z[t][5][tx[0]][2]=0
                reject('masked_pick',g,r,z)
            if typ==1:
                x=copy.deepcopy(r);x['ops'][t][3]*=2;x['ops'][t][4]-=tx[3]
                reject('double_charge',g,x,menus)
                z=copy.deepcopy(menus);z[t][5][tx[0]][1]=tx[2]+1
                reject('unaffordable',g,r,z)
            if typ==2:
                x=copy.deepcopy(r);x['ops'][t][0]=10
                reject('curse',g,x,menus)
                prev=next((p for j,p in enumerate(r['ops'][:t]) if menus[j][4]==2 and p[0]>=0),None)
                if prev:
                    x=copy.deepcopy(r);x['ops'][t][0]=prev[0]
                    reject('repeat_upgrade',g,x,menus)
        if len(tests)==7:break
    assert len(tests)==7
    bad,_=reader.gate([[1,15,0,-1,0,0,0,0,reader.start],[2,30,0,0,0,0,0,0,[99999]*11]])
    assert bad==[[0,'resources'],[1,'unknown_card']]
    return sorted(tests)+['native_negative_gold','native_bad_card']
