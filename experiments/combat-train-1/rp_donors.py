"""Second walk of all assigned donor batteries. Do not publish any donor outcomes before lock."""
from rp_prove import *
if __name__=='__main__':
    guard()
    parents=R/'eligible.json.gz';survey=obj(parents)
    assert survey['source']==pin(R/'confirmation/parents.json.gz')
    checked=[]
    with ProcessPoolExecutor(3) as pool:
        for j,entry in enumerate(pool.map(donor,survey['parents']),1):
            checked.append(entry)
            if j%128==0:print('verified',j,flush=True);guard()
    print(stable(R/'checked.json.gz',dict(survey=pin(parents),reader=sha(T/'rp_prove.py'),verified=checked)),flush=True)
