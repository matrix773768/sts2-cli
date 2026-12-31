"""Post-freeze sensitivity. Restore all omitted old competitors, identical keys and public policy."""
import joint_f6 as j
from lab_f6 import *
original=j.union
def additions(q,cfg):
    r=original(q,cfg)
    plan=r['offline']
    plan['joint']=[w for w in plan['old']if w not in plan['joint']]
    return r
if __name__=='__main__':
    j.union=additions
    j.diagnostic('beta','rest','compat',[])
