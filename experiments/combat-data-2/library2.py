"""Read-only DATA-2 interface. python -B library2.py sample --n 32 --seed 42
Use Dataset.sample for a public-only C batch, Dataset.chain for full within-combat order.
All terminal outcomes and action traces are excluded from input-only samples.
"""
from contract2 import *
import argparse,random,math
FIELDS=set('bag block bottom choice discard enemies energy exhaust gold hand hp max_energy max_hp phase play potion_slots potions powers relics round stars terminal top turn'.split())
ZONES=('hand','play','discard','exhaust','top','bottom')
def check_board(b):
    assert set(b)==FIELDS and type(b['hp'])is int
    assert all(type(n)is int and n>0 for x,n in b['bag'])
def extra_turn(v,i):
    """Round may permanently trail the player's turn count after an extra turn."""
    prev=v['cuts'][i-1]['state'] if i else v['states'][0][0]
    b=v['cuts'][i]['state']
    return b['turn']>prev['turn'] and b['round']==prev['round']
def decoded(v):
    # The physical v1 bit represents cumulative offset. User-facing extra is per turn.
    for i,c in enumerate(v['cuts']):
        c['round_offset']=c['extra'];c['extra']=extra_turn(v,i)
    return v
def encoded(v):
    if not v['cuts'] or 'round_offset'not in v['cuts'][0]:return v
    cs=[]
    for i,c in enumerate(v['cuts']):
        assert c['extra'] is extra_turn(v,i)
        q=c.copy();q['extra']=q.pop('round_offset');cs.append(q)
    return dict(v,cuts=cs)
def check(v,plan):
    """Rebuild identities, C clock and labels from frames and independent proof facts."""
    v=encoded(v)
    assert v['version']==1 and v['plan']==plan and v['full'] is True and v['split']=='train'
    assert v['battle']==sig([plan,v['entry']]) and len(v['ancestor'])==len(v['entry'])==64
    assert sig({k:x for k,x in v.items()if k!='proof'})==v['proof']
    regular=v['source']=='fresh-ordinary'
    assert v['cell']==str(v['initial']['act'])+v['cell'][1:]
    if regular:assert v['cell']in ('2Normal','2Weak')
    else:assert v['cell'][1:]in ('Elite','Boss')
    assert v['initial']['floor']==v['floor']
    end=v['hp_T'];steps=v['actions'];frames=v['states'];writes=v['writes'];cs=v['cuts'];proof=v['witnesses']
    assert type(end)is int and end>=0 and v['result']==('win'if end else 'death')
    assert v['status']in ('BattleVictory','Boss1Clear','Boss2Clear','Death')and(end==0)==(v['status']=='Death')
    assert len(cs)==v['native_count']and steps and len(frames)==len(steps)
    assert proof['nativeC']==sig([[x['step'],x['state']] for x in cs])
    for k in ('binding','lift','boundary','frames','labels','trace','nativeC','issued','menu'):assert len(proof[k])==64
    assert proof['checks']['roots']==len(proof['forecast'])
    assert sig([frames[0][0],frames[0][2],frames[0][3]])==proof['menu']
    assert sig([v['initial'],frames[0][0],v['initial_before']])==v['parent']['opening']
    hp=frames[0][0]['hp'];n=0;act=0;loss=heal=0;current=0;events=0
    for i,(state,slots,legal,mask)in enumerate(frames):
        check_board(state)
        a,name,stop=steps[i];assert type(a)is int and 0<=a<len(legal)and mask!=a and name==legal[a]
        assert hp==state['hp']and n<=stop<=len(writes)
        events+=1
        while current<len(cs) and cs[current]['step']==i:
            c=cs[current];b=c['state'];check_board(b)
            assert c['i']==current and c['event']==events and n<=c['write']<=stop
            assert b['phase']=='PlayerTurnStart' and b['terminal']is None
            assert b['hp']==(hp if c['write']==n else writes[c['write']-1][1])
            more=current+1<len(cs) and cs[current+1]['step']==i
            if more:kind='skipped'
            elif i+1==len(steps):kind='terminal'
            elif frames[i+1][0]['turn']!=b['turn'] or not frames[i+1][2]:kind='no_choice'
            else:kind='pending' if frames[i+1][0]['choice']is not None else 'play'
            assert (c['d'],c['kind'])==((i+1 if kind in ('play','pending')else None),kind)
            assert c['extra']==(b['turn']!=b['round'])
            if c['slot'] is not None:assert len(c['slot'])==len(b['enemies'])==len(set(c['slot']))
            current+=1;events+=1
        for h,g in writes[n:stop]:
            assert h==hp;loss+=max(h-g,0);heal+=max(g-h,0);hp=g
        n=stop
    assert hp==end and current==len(cs) and n==len(writes)
    assert [v['loss'],v['heal']]==[loss,heal]
    for field,kind in [('drink','DrinkPotion'),('discard','DiscardPotion')]:
        assert v[field]==sum(op.startswith(kind)for _,op,_ in steps)
    after=end;remaining=0;offset=len(writes);link='T'
    for c in reversed(cs):
        assert c['next']==link and type(c['next'])==type(link)
        h=c['state']['hp'];stream=writes[c['write']:offset]
        assert c['loss']==sum(max(0,p-q)for p,q in stream) and c['heal']==sum(max(0,q-p)for p,q in stream)
        change=h-after
        assert change==c['delta']==c['loss']-c['heal']
        remaining+=change
        assert c['y']==h-end==remaining
        offset=c['write'];link=c['i'];after=h
    return True
def prior(v,i):
    """Only events at or before C, with stable first-seen public slots and explicit unknowns."""
    c=v['cuts'][i];k=c['step']
    before=[dict(board=b,slots=slots,action=v['actions'][t][1])for t,(b,slots,_,_)in enumerate(v['states'][:k+1])]
    return dict(deck=v['initial']['deck'],entry=v['initial'],board=c['state'],slots=c['slot'],
        history=before,extra_turn=extra_turn(v,i),earlier_c=[(q['step'],q['state'],q['slot']) for q in v['cuts'][:i]],
        mask=dict(identity_missing=c['slot'] is None,private_draw_order=True,hidden_intents=True))
def label(v,i):
    c=v['cuts'][i];n=c['next'];end=v['hp_T']
    return dict(h=c['state']['hp'],hp_next=end if n=='T' else v['cuts'][n]['state']['hp'],hp_T=end,
        y=c['y'],delta=c['delta'],next=n,win=v['result']=='win',termination=v['status'],loss=c['loss'],heal=c['heal'])
def provenance(flag):
    if flag&2:return 'drawn'
    if flag&1:return 'retained'
    if flag&4:return 'generated'
    return 'unknown'
def d_info(v,i,arrival=None):
    c=v['cuts'][i];j=c['d']
    if j is None:return dict(step=None,reason=c['kind'])
    b,slots,menu,mask=v['states'][j]
    tags=[0]*len(b['hand'])if arrival is None else arrival[1]
    assert len(tags)==len(b['hand'])
    return dict(step=j,kind=c['kind'],board=b,slots=slots,menu=menu,mask=mask,hand=b['hand'],
        draw_events=None if arrival is None else arrival[0],provenance=list(map(provenance,tags)),
        generated=[None if not x else bool(x&4)for x in tags],present_at_C=[None if not x else bool(x&1)for x in tags])
def obs(v,i):
    c=v['cuts'][i]
    return sig([v['initial']['deck'],c['state']])
def summary(v):
    return [v['battle'],v['entry'],v['ancestor'],v['cell'],v['source'],len(v['cuts']),v['proof']]
def index(folder,plan,full=True):
    if folder.parent.name in ('shards','validation') or (folder/'seal.json').exists():
        seal=read(folder/'seal.json')
        assert seal==dict(closed=digest(folder/'closed.json'),receipt=digest(folder/'receipt.gz'))
    lock=read(folder/'closed.json')
    assert lock['plan']==plan and lock['index']==digest(folder/'index.gz')
    if full:assert lock['file']==digest(folder/'data.bin')
    ix=read(folder/'index.gz')
    assert len(ix)==lock['count'] and sum(q[0][5]for q in ix)==lock['cuts']
    at=0
    for row,p,n,k in ix:
        assert p==at and n>0 and len(k)==64
        at+=n
    assert at==(folder/'data.bin').stat().st_size
    return ix
def pull(folder,item,plan,audit=True):
    row,offset,size,h=item
    with (folder/'data.bin').open('rb')as fp:fp.seek(offset);b=fp.read(size)
    assert sha(b)==h
    v=orjson.loads(zlib.decompress(b))
    assert summary(v)==row and v['plan']==plan
    if audit:check(v,plan)
    return v
class Dataset:
    def __init__(self,home=W,verify=False,only=None):
        assert __debug__
        root=self.root=Path(home)
        self.hands=None
        z=read(root/'plan.json');self.plan=z['plan'];assert sig(z['contract'])==self.plan
        if (root/'closed.json').exists():
            trusted=read(root/'closed.json')
            assert trusted['plan']==self.plan and trusted['release']==digest(root/'release.json')
        if only is not None:parts=only
        elif (root/'release.json').exists():
            release=read(root/'release.json')
            assert release['plan']==self.plan
            self.hands=release.get('hands',{})
            if (root/'closed.json').exists():assert digest(root/'release.json')==read(root/'closed.json')['release']
            parts=[]
            for k,h in release['parts']:
                assert Path(k).name==k and digest(root/'shards'/k/'closed.json')==h
                assert digest(root/'shards'/k/'seal.json')==release['sealed'][k]
                if verify and k in self.hands:assert digest(root/'hands'/(k+'.gz'))==self.hands[k]
                parts.append(root/'shards'/k)
        else:parts=sorted((root/'shards').glob('s*'))
        self.bykey={};self.pool=defaultdict(list);self.batches=[];seen=set();self.n=0
        for path in parts:
            rows=index(path,self.plan,verify);self.batches.append(path)
            for x in rows:
                k,entry,ancestor,cell,source,count,_=x[0]
                assert k not in self.bykey and entry not in seen
                seen.add(entry);self.bykey[k]=(path,x)
                if count:self.pool[ancestor].append(k)
                self.n+=count
        if only is None and (root/'release.json').exists():
            assert release['size']==[len(self.bykey),self.n,len(self.pool)]
    def battle(self,k,audit=True):return decoded(pull(*self.bykey[k],self.plan,audit))
    def chain(self,k):
        v=self.battle(k);folder=self.bykey[k][0]
        extra=self.root/'hands'/(folder.name+'.gz')
        lines=[None]*len(v['cuts'])
        if self.hands is not None and folder.name in self.hands:
            assert digest(extra)==self.hands[folder.name]
        if extra.exists() and (self.hands is None or folder.name in self.hands):
            t=read(extra)
            assert t['seal']==digest(folder/'seal.json')
            proof,lines,response=t['results'][k]
            assert proof==v['proof']and len(lines)==len(v['cuts']) and len(response)==64
        return [dict(public=prior(v,i),label=label(v,i),D=d_info(v,i,a)) for i,a in enumerate(lines)]
    def keys(self,cell=None,source=None,ancestor=None):
        for k,(_,item)in self.bykey.items():
            row=item[0]
            if cell and row[3]!=cell or source and row[4]!=source or ancestor and row[2]!=ancestor:continue
            yield k
    def draw(self,n,seed=0,cell=None,source=None):
        pool=self.pool
        if cell or source:
            pool=defaultdict(list)
            for k in self.keys(cell,source):
                r=self.bykey[k][1][0]
                if r[5]:pool[r[2]].append(k)
        rng=random.Random(seed);a=list(pool)
        if not a:raise ValueError('empty stratum')
        donors=rng.sample(a,n)if len(a)>=n else rng.choices(a,k=n)
        return [(k,rng.randrange(self.bykey[k][1][0][5])) for k in (rng.choice(pool[u])for u in donors)]
    def batch(self,ids,fields='public'):
        assert fields in ('public','label','both')
        for k,i in ids:
            v=self.battle(k,False)
            if not 0<=i<len(v['cuts']):raise IndexError(i)
            if fields=='public':yield prior(v,i)
            elif fields=='label':yield label(v,i)
            else:yield prior(v,i),label(v,i)
    def sample(self,n,seed=0,cell=None,source=None,fields='public'):
        return list(self.batch(self.draw(n,seed,cell,source),fields))
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('mode',choices=['sample','battle','chain','verify'])
    a.add_argument('--key');a.add_argument('--n',type=int,default=16);a.add_argument('--seed',type=int,default=0)
    a.add_argument('--cell');a.add_argument('--source');a.add_argument('--home',type=Path,default=W)
    opt=a.parse_args();db=Dataset(opt.home,verify=opt.mode=='verify')
    if opt.mode=='sample':
        ids=db.draw(opt.n,opt.seed,opt.cell,opt.source)
        rows=list(db.batch(ids,'both'));print(len(db.bykey),db.n,len(db.pool),len(rows),ids[0],rows[0][1])
    elif opt.mode=='verify':print(len(db.bykey),db.n,len(db.pool))
    else:
        key=opt.key or next(db.keys(opt.cell,opt.source))
        print(orjson.dumps(db.battle(key) if opt.mode=='battle'else db.chain(key)).decode())
