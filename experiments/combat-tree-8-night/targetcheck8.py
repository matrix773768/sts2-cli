"""Separate the frozen matched-root producer from the clean Windows multiprocessing path."""
import sys
if __name__=='__main__':
    standard=list(sys.path)
    import counter8night as c
    f=c.locked()
    label='targeted'
    path=c.OUT/'reprices'/label/'plan.json'
    assert not path.exists()
    assert ['R','K']==f['review']['secondary']and 32 in f['review']['trials']
    meta,rows=c.pair_ledger('R','K',8,3750)
    sys.path[:]=standard
    c.fork8.run(label,f['tag'],meta,rows,32,6,'frozen')
