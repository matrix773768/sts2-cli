"""Resolve the TREE-2 transfer namespace before loading the older engine helpers."""
import transfer2, northproof, crosspanel, sys
if __name__=='__main__':
    op, *args=sys.argv[1:]
    {'cold':crosspanel.cold,'timeit':crosspanel.timeit,'costs':crosspanel.costs}[op](*args)
