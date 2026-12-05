"""Four without-replacement pools and the frozen same-root objective."""
from dataclasses import dataclass
import numpy as np
import torch

from study_paths import SEED


def same_root(error,strength=3):
    mean=error.mean(1)
    centered=error-mean[:,None]
    return mean.square().mean()+strength*centered.square().mean(),mean,centered


def objective(pred,target):
    error=target-pred
    grouped=error[:64].reshape(16,4)
    delta=error[64:]
    g,mean,centered=same_root(grouped)
    loss=.4*g+.6*delta.square().mean()
    return loss,grouped,mean,centered,delta


def correctness():
    r=torch.randn(160,generator=torch.Generator().manual_seed(SEED),dtype=torch.float64).requires_grad_()
    g=r[:64].reshape(16,4); n=r[64:]
    one=.4*same_root(g,1)[0]+.6*n.square().mean()
    torch.testing.assert_close(one,r.square().mean())
    pair=torch.triu_indices(4,4,1)
    explicit=g.mean(1).square().mean()+3/16*(g[:,pair[0]]-g[:,pair[1]]).square().sum(1).mean()
    central=same_root(g)[0]
    torch.testing.assert_close(explicit,central)
    torch.testing.assert_close(torch.autograd.grad(explicit,r,retain_graph=True)[0],
                               torch.autograd.grad(central,r)[0])
    torch.testing.assert_close(same_root(g+11)[2],same_root(g)[2])
    predicted_loss=torch.tensor([1.],requires_grad=True)
    target_loss=torch.tensor([5.]) # 12 current HP and 7 final HP
    value_error=(12-predicted_loss)-7
    torch.testing.assert_close(value_error,target_loss-predicted_loss)
    value_error.square().backward()
    assert predicted_loss.grad.item()==-8.
    return dict(lambda1_is_mse=True, explicit_pairs_and_gradient=True, group_shift_invariant=True,
                signed_hp_gradient=-8.0)


@dataclass
class Pool:
    values: np.ndarray
    perm: np.ndarray
    visits: np.ndarray
    at: int=0
    epochs: int=0


class Sampler:
    def __init__(self,cache,seed=SEED):
        self.rng=np.random.default_rng(seed)
        self.cache=cache
        self.pools={}
        for tag,values in cache.pools.items():
            self.pools[tag]=Pool(values,self.rng.permutation(len(values)),np.zeros(len(values),np.uint16))
        self.duplicates=0

    def take(self,tag,n,used=None):
        p=self.pools[tag]
        selected=[]
        for _ in range(n):
            if p.at==len(p.perm):
                p.at=0
                p.epochs+=1
                self.rng.shuffle(p.perm)
            if used is not None:
                for j in range(p.at,min(len(p.perm),p.at+64)):
                    if int(self.cache.meta[p.values[p.perm[j]],2]) not in used:
                        p.perm[p.at],p.perm[j]=p.perm[j],p.perm[p.at]
                        break
                world=int(self.cache.meta[p.values[p.perm[p.at]],2])
                self.duplicates+=world in used
                used.add(world)
            idx=p.perm[p.at]
            p.visits[idx]+=1
            selected.append(p.values[idx])
            p.at+=1
        return np.asarray(selected,np.int32)

    def next(self):
        used=set()
        g0=self.take((0,"G"),8,used);g1=self.take((1,"G"),8,used)
        n0=self.take((0,"N"),48);n1=self.take((1,"N"),48)
        g=np.concatenate((g0,g1))[:,None]+np.arange(4)
        return np.concatenate((g.ravel(),n0,n1))

    def state(self):
        return dict(rng=self.rng.bit_generator.state,duplicates=self.duplicates,
                    pools={k:dict(perm=p.perm,visits=p.visits,at=p.at,epochs=p.epochs)
                           for k,p in self.pools.items()})

    def restore(self,state):
        self.rng.bit_generator.state=state["rng"]
        self.duplicates=state["duplicates"]
        for k,row in state["pools"].items():
            p=self.pools[k]
            assert len(row["perm"])==len(p.values)
            p.perm,p.visits,p.at,p.epochs=(row[q] for q in ("perm","visits","at","epochs"))

    def coverage(self):
        result={}
        for (room,tag),p in self.pools.items():
            n=int(np.count_nonzero(p.visits))
            total=int(p.visits.sum())
            result[f"{room}/{tag}"]=dict(eligible=len(p.values),unique=n,seen=total,
                unique_C=n*(4 if tag=="G" else 1),total_C=total*(4 if tag=="G" else 1),
                covered_fraction=n/len(p.values),repeats=total-n,epochs=p.epochs,
                worlds=len(np.unique(self.cache.meta[p.values[p.visits>0],2])))
        result["repeated_G_world_slots"]=self.duplicates
        return result
