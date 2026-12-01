"""Run the actual trainer with an additional assertion at its first optimizer boundary."""
import runpy
from freeze import *
import curriculum_ppo
from common import save
if __name__=="__main__":
    original=curriculum_ppo.update
    def verify(net,opt,data,mb,micro):
        frozen=pickle.loads((OUT/"selected.pkl").read_bytes())
        for i,(a,b) in enumerate(zip(data,frozen,strict=True)):
            assert a[:1]+a[2:]==b[:1]+b[2:],i
            for k,v in vars(b[1]).items():
                other=getattr(a[1],k)
                if k=="graph":
                    assert all(np.array_equal(x,y) for x,y in zip(v,other)),i
                else:
                    assert np.array_equal(other,v), (i,k)
        save(OUT/"first-batch.json",dict(rows=len(data),weights=sha(OUT/"reconstruction/capacity.bin"),
            reference=sha(OUT/"selected.pkl"),all_fields_equal=True))
        return original(net,opt,data,mb,micro)
    compared=False
    def once(*args):
        global compared
        if compared:return original(*args)
        compared=True
        return verify(*args)
    curriculum_ppo.update=once
    runpy.run_path(str(REPO/"engine/Curriculum/train.py"),run_name="__main__")
