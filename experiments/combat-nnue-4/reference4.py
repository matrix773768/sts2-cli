"""High precision tune blocks. No physical labels."""
from collect4 import *
def run(ops):
    _,_,(fit,dev),_=data()
    for op in ops:
        if op in ['x0','x1']:
            collect(op,[(j,0,0) for j in dev[:656]],trials['A' if op=='x1' else 'base'],'exact4',exact=96)
        elif op.startswith('ref'):
            collect(op,[(j,0,32) for j in dev[:656]],trials['A'],op,pair=1)
        elif op=='audit':
            collect(op,[(j,0,3) for j in dev[:20]],trials['A'],op,pair=2,exact=12)
        elif op in ['pilot4','pilot8','pilot16','pilot32','pilot64']:
            n=int(op[5:])
            collect(op,[(j,0,n) for j in fit[:(1024 if n<=16 else 384)]],trials['base'],'control4')
        elif op=='prices':
            collect(op,[(j,0,0) for j in fit],trials['base'],'prices')
        else:raise ValueError(op)
if __name__=='__main__':run(sys.argv[1:])
