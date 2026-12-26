"""Stress untrained combinations with a fresh recipe and fresh public starts."""
import mixqa5 as m
from mixqa5 import *
def var(n,off,seed0):
    previous=random.Random
    # Reproducibly perturb the recipe, local to this generator only.
    r=previous(seed0)
    for a in (ENCS,EFFECTS,BASIC,RELS,POTION):r.shuffle(a)
    for tag,inp in mixtures(n,off,0):
        c=inp['control']
        if r.randrange(7)==0:c['relics']=r.choice([['RippleBasin','Orichalcum'],['Orichalcum','RippleBasin'],['LetterOpener','Vambrace'],['Vajra','OrnamentalFan']])
        yield tag,inp
if __name__=='__main__':exercise(sys.argv[1],sys.argv[2],var(*map(int,sys.argv[3:])))
