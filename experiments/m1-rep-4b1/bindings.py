"""Compare resident reindexing with independent record-wise token preparation and collation."""
from diagnose import *
from capacity import batch
from paths import FORMS
from verify_capacity import load_data
from common import save

def check(mode,records,chosen):
    resident=Rollout(records,mode,"cuda",True,False)
    n=len(records)
    fields=set()
    # Preserve natural collection order, then permute across the entire rollout.
    for order in (np.arange(n),np.random.default_rng(2440).permutation(n)):
        for ids in torch.from_numpy(order).split(768):
            subset=[records[i] for i in ids]
            expected=batch(subset,mode,FORMS)
            got=resident.select(ids)
            for k,v in got.items():
                if k=="size":assert v==len(ids)
                else:
                    assert torch.equal(v.cpu(),expected[k]),(mode,k)
                fields.add(k)
            if chosen is not None:
                cuts=got["menu_norm"].flatten().long().cpu()
                ai=torch.tensor([chosen[i] for i in ids])+cuts.cumsum(0)-cuts
                assert torch.equal(got["action_owner"].cpu()[ai],torch.arange(len(ids)))
    return dict(records=n,orders=2,exact_fields=sorted(fields))
if __name__=="__main__":
    rows=pickle.loads((OUT/"selected.pkl").read_bytes())
    _,panel=load_data()
    save(HERE/"bindings.json",dict(fault=check("B2",[r[1] for r in rows],[r[4] for r in rows]),
         plus=check("C+2",[r for r in panel if r.m and r.group=="frozen"],None)))
