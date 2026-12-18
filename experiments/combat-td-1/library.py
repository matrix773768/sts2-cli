"""One immutable parent-linked public shard and a disposable W encoder cache.
No actor receives the envelope, proof, split, absolute time, target or future trajectory.
"""
from night import *
from act2_c_inventory import ShardRows,compact,ZONES
from rp_history import expand
from hashlib import sha256
from functools import lru_cache
sys.path.insert(0,str(REPO/'engine/TemporalValue'))
from temporal_mechanics import GRAPHS,species,enemy_reference

SCHEMA='sts2.public-c.data1.v1'
def digest(x):return sha256(packed(x)).hexdigest()
def split(seed):
    return 'dev' if int(digest(['data1.ancestor',seed])[:12],16)%10==0 else 'train'
def room_group(r):
    return 'Ordinary' if r in ('Normal','Weak') else r
def build_id(e):
    return digest([sorted(e['deck'],key=packed),sorted(e['relics'],key=packed),e['max'],e['belt']])
def valid_c(b):
    return b['hp']>0 and b['phase']=='PlayerTurnStart' and b['terminal'] is None
def public_fields(b):
    return (set(b)>={'turn','round','phase','powers','relics','potions','hp','max_hp','energy','max_energy',
                     'block','potion_slots','gold','stars','terminal','choice','bag',*ZONES} and
            all(set(e)>={'kind','hp','max_hp','block','intent','visible_intents','previous_intent',
                         'consecutive','powers','attack'} for e in b['enemies']))
def td_ok(turns):
    return bool(turns) and turns==list(range(2,len(turns)+2))
def ids(raw,n,seen):
    if raw is None or len(raw)!=n or len(set(raw))!=n:return None
    return [seen.setdefault(u,len(seen)) for u in raw]
def point_mask(b):
    assert public_fields(b)
    # Rule coverage is conservative. A schema-valid row need not identify a phase.
    live=[e for e in b['enemies'] if e['hp']>0]
    return int(bool(live) and all(species(e) in GRAPHS and species(e)!='Wriggler' for e in live))
class Writer:
    def __init__(self):
        self.enc=ShardRows();self.fs=[];self.arr=[];self.meta=[];self.audit=[]
        self.index=[];self.counts=Counter();self.dup={};self.parent=[]
    def add(self,s,route,partition,f,receipt,policy='P0'):
        e=f['permanent'];act=e['act'];room=f['room'];step=f['entry_step']
        assert act in (2,3) and e['ascension']==10 and partition in ('train','dev','retired-dev','pilot')
        assert f['deck']==e['deck'] and e['floor']==f['floor']
        assert f['entry']>0 and f['actions'] and [x[0] for x in f['actions']]==list(range(step,step+len(f['actions'])))
        y=f['hp'];assert isinstance(f['win'],bool) and ((f['win'] and y>0) or (not f['win'] and y==0))
        actions=[a[1:] for a in f['actions']]
        assert f['potions']==sum(name.startswith('DrinkPotion') for _,name in actions)
        assert f['entry']==f['opening']['hp']
        ent=digest([e,f['enc'],room,f['opening'],f['before'],f['entry']])
        path=digest([s,policy,ent,actions,[[k-step,b] for k,b,_ in f['cs']],y,f['win'],f['after']])
        self.counts['physical']+=1
        if path in self.dup:
            self.audit.append([receipt,step,self.dup[path]])
            self.counts['repeat']+=1
            return
        fi=self.dup[path]=len(self.fs)
        deck=[self.enc.card(c) for c in f['deck']]
        opening=compact(f['opening'],self.enc)
        old={};o_ids=ids(f['roster'][0][1],len(opening['enemies']),old)
        pts=[];turns=[];first=len(self.arr);next_step=step
        ch=[];rules=[];rosters=[]
        # Only the current and preceding public observations are exposed to encoders.
        for j,(k,b,u) in enumerate(f['cs']):
            assert next_step<=k<step+len(actions) and valid_c(b),(s,step,k)
            next_step=k+1
            turns.append(b['turn'])
            r=point_mask(b);rules.append(r)
            ci=ids(u,len(b['enemies']),old);rosters.append(int(ci is not None))
            c=compact(b,self.enc)
            pts.append([k,c,ci])
            ch.append(digest([b,e['deck']]))
            idx=self.enc.board(c,deck,self.enc.cards)
            assert idx and min(idx)>0
            self.arr.append(idx)
            self.meta.append([fi,k,b['hp'],y,1+len(b['enemies']),j,r])
        chain=td_ok(turns)
        self.counts[room]+=1;self.counts['C']+=len(pts);self.counts['chains']+=int(chain)
        self.counts['identity_missing']+=len(pts)-sum(rosters)
        ix=dict(seed=s,act=act,room=room,enc=f['enc'],floor=f['floor'],route=route,partition=partition,
                policy=policy,receipt=receipt,entry_step=step,last=step+len(actions)-1,entry=f['entry'],Y=y,
                win=f['win'],used=f['potions'],build=build_id(e),entrance=ent,trace=path,first=first,
                C=len(pts),obs=ch,TD=chain,mapped=sum(rules),rosters=sum(rosters))
        self.index.append(ix)
        self.fs.append(dict(permanent=dict(e,deck=deck),opening=opening,slots=o_ids,actions=actions,
                            before=f['before'],after=f['after'],cs=pts))
    def save(self,dest,source,extra):
        gate(1250000000)
        nonce=str(time.time_ns())
        data=dict(schema=SCHEMA,cards=[orjson.loads(c) for c in self.enc.card_ids],fights=self.fs)
        public=put(dest/(nonce+'.public.gz'),data)
        vals=np.asarray([n for row in self.arr for n in row],np.int32)
        ptr=np.r_[0,np.cumsum([len(row) for row in self.arr],dtype=np.int32)]
        meta=np.asarray(self.meta,dtype=np.int32).reshape(-1,7)
        # -1 = certified end, -2 = MC only (turn coverage not certified)
        to=np.full(len(meta),-2,np.int32)
        for v in self.index:
            if v['TD']:
                lo=v['first'];hi=lo+v['C']
                to[lo:hi-1]=np.arange(lo+1,hi);to[hi-1]=-1
        cache=put_np(dest/(nonce+'.npz'),table=np.asarray(self.enc.table,dtype=np.float32),
                     values=vals,ptr=ptr,meta=meta,loss=meta[:,2]-meta[:,3],to=to)
        catalog=put(dest/(nonce+'.index.gz'),dict(fights=self.index,same=self.audit,parents=self.parent))
        receipt=dict(schema=SCHEMA,kind=source,clock=now().isoformat(),public=public,cache=cache,index=catalog,
                     counts=self.counts,extra=extra,encoder=sha(REPO/'engine/CombatValue/encode.py'))
        # Reread all three payloads before committing this shard.
        v=Shard(receipt)
        assert len(v.raw()['fights'])==len(self.fs)
        return put(dest/'ready.json',receipt)
class Shard:
    def __init__(self,ref):
        self.r=read(open_pin(ref)) if 'path' in ref else ref
        assert self.r['schema']==SCHEMA
        cat=obj(open_pin(self.r['index']))
        self.fights=cat['fights'];self.parents=cat['parents']
        with np.load(open_pin(self.r['cache']),allow_pickle=False) as z:
            self.table,self.values,self.ptr,self.meta,self.loss,self.to=[z[k] for k in ('table','values','ptr','meta','loss','to')]
        assert len(self.to)==len(self.meta)==len(self.ptr)-1==self.r['counts'].get('C',0)
        assert np.array_equal(self.loss,self.meta[:,2]-self.meta[:,3])
        assert np.isfinite(self.table).all() and self.ptr[-1]==len(self.values) and np.all(np.diff(self.ptr)>0)
        assert len(self.values)==0 or (self.values.min()>0 and self.values.max()<len(self.table))
        for i,f in enumerate(self.fights):
            a=f['first'];b=a+f['C']
            assert np.all(self.meta[a:b,0]==i) and np.all(self.meta[a:b,3]==f['Y'])
            if f['TD']:assert np.array_equal(self.to[a:b],np.r_[np.arange(a+1,b),-1])
            else:assert np.all(self.to[a:b]==-2)
    def raw(self):
        data=obj(open_pin(self.r['public']))
        assert data['schema']==SCHEMA
        return data
    def tokens(self,i):return self.table[self.values[self.ptr[i]:self.ptr[i+1]]]
    @staticmethod
    def state(raw,i,j):
        f=raw['fights'][i];cards=raw['cards']
        return expand(f['cs'][j][1],cards),[cards[k] for k in f['permanent']['deck']]
    @staticmethod
    def prefix(raw,i,j):
        f=raw['fights'][i];cards=raw['cards']
        return [(expand(f['opening'],cards),f['slots'])]+[(expand(b,cards),u) for _,b,u in f['cs'][:j+1]]
