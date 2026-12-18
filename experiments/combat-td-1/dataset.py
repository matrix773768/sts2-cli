"""Sealed DATA1 public reader. Raw immutable shards are authoritative; W cache is replaceable."""
from night import *
from library import Shard,room_group
from functools import lru_cache

VIEW=X/'catalog'
FIGHT=np.dtype([('seed','<u4'),('group','<u2'),('source','<u2'),('enc','<u2'),('act','u1'),('room','u1'),
                ('split','u1'),('policy','u1'),('ordinal','<u4'),('shard','<u4'),('off','<i4'),('n','<i4'),
                ('td','u1'),('win','u1'),('entry','<i4'),('y','<i4'),('used','<i4'),('mapped','<i4'),('roster','<i4'),
                ('build','V32'),('entrance','V32'),('trace','V32')])
POINT=np.dtype([('battle','<i4'),('h','<i4'),('y','<i4'),('step','<i4'),('groups','<i4'),('next','<i4'),
                ('ptr','<i8'),('len','<i4'),('rule','u1'),('obs','V32')])
TYPES=dict(fights=FIGHT,points=POINT,table=np.dtype('<f4'),indices=np.dtype('<i4'))
class Dataset:
    """No sampling across partitions, acts or policy identities. IDs stay outside the features."""
    def __init__(self,manifest=VIEW/'release.json',verify=False):
        self.path=Path(manifest)
        self.index=read(self.path);assert self.index['format']=='combat.data1.mmap.v1'
        self.enums=self.index['enums']
        for k,t in TYPES.items():
            ref=self.index['files'][k]
            f=open_pin(ref) if verify else ASSET/ref['path']
            assert f.stat().st_size==ref['bytes']
            value=np.memmap(f,dtype=t,mode='r')
            setattr(self,k,value.reshape(-1,16) if k=='table' else value)
        assert len(self.points)==self.index['C'] and len(self.fights)==self.index['battles']
    def label(self,k,x):return self.enums[k][int(x)]
    def number(self,k,value):return self.enums[k].index(value)
    @lru_cache(8)
    def public_shard(self,i):
        ref=self.index['shards'][int(i)]
        v=Shard(ref)
        return v.raw(),v.fights
    def resolve(self,r):
        p=self.points[int(r)]
        f=self.fights[p['battle']]
        raw,ix=self.public_shard(int(f['shard']))
        i=int(f['ordinal']);j=int(r-f['off'])
        assert 0<=j<f['n'] and ix[i]['trace']==f['trace'].tobytes().hex()
        return raw,i,j
    def public(self,r):
        return Shard.state(*self.resolve(r))
    def history(self,r):
        return Shard.prefix(*self.resolve(r))
    @lru_cache(32)
    def pool(self,act,room,policy='P0',partition='train',td=False,sources=None):
        if partition not in ('train','dev'):raise ValueError('retired / unknown partition')
        f=self.fights
        ok=(f['act']==act)&(f['policy']==self.number('policy',policy))&(f['split']==self.number('split',partition))&(f['n']>0)
        ok&=f['group']==self.number('group',room)
        if td:ok&=f['td'].astype(bool)
        if sources is not None:ok&=np.isin(f['source'],[self.number('source',s) for s in sources])
        ids=np.flatnonzero(ok)
        ids=ids[np.argsort(f['seed'][ids],kind='stable')]
        assert len(ids),'empty stratum'
        seeds,ptr,count=np.unique(f['seed'][ids],return_index=True,return_counts=True)
        return seeds,ptr,count,ids
    def draw(self,rng,n,act,room,policy='P0',partition='train',td=False,sources=None):
        families,ptr,count,ids=self.pool(act,room,policy,partition,td,sources)
        a=rng.choice(len(families),n,replace=n>len(families))
        b=self.fights[ids[ptr[a]+rng.integers(count[a])]]
        return b['off'].astype(np.int64)+rng.integers(b['n'])
    def matrices(self,ids):
        ids=np.asarray(ids)
        assert ids.ndim==1 and len(ids) and ids.min()>=0 and ids.max()<len(self.points)
        p=self.points[ids];ix=np.arange(p['len'].max())
        pos=ix[None,:]+p['ptr'][:,None]
        mask=ix[None,:]<p['len'][:,None]
        x=np.zeros(pos.shape,np.int32);x[mask]=self.indices[pos[mask]]
        # Remap only touched entities. Row 0 is invariant padding.
        sel,remap=np.unique(np.r_[0,x.ravel()],return_inverse=True)
        args=(np.ascontiguousarray(self.table[sel]),remap[1:].reshape(x.shape).astype(np.int32),int(p['groups'].max()))
        return args,(p['h']-p['y']).astype(np.float32)
    def torch_batch(self,ids,device='cpu'):
        import torch
        (tab,rows,g),target=self.matrices(ids)
        return (torch.as_tensor(tab,device=device),torch.as_tensor(rows,device=device),g),torch.as_tensor(target,device=device)
    def chain(self,i):
        f=self.fights[i]
        if not f['td']:raise ValueError('not a continuous chain')
        r=np.arange(f['off'],f['off']+f['n'])
        assert np.all(self.points['battle'][r]==i) and np.array_equal(self.points['next'][r],np.r_[r[1:],-1])
        return r
