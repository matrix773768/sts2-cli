"""One joined executable for the separate Act II extension."""
import hive12 as h
from hive12 import *
from repair12 import revised_stage
ROOT7=OUT/'hive/unified'
TAG7='b7'
RULE7='hive3'
def build7():
    verify()
    assert not ROOT7.exists()
    assert all(sha(t.encode())==digest(OUT/RULE7/k)for k,t in src().items())
    pack.BUILD=ROOT7;pack.SRC12=ROOT7/'source'
    pack.revised=src
    pack.save=lambda k,d:save(k.replace('unified/','hive/unified/',1),d)
    stage=types.FunctionType(revised_stage.__code__,dict(revised_stage.__globals__,NEW=ROOT7,REPAIR=OUT/'hive'))
    types.FunctionType(pack.build.__code__,dict(vars(pack),stage=stage))(TAG7)
if __name__=='__main__':build7()
