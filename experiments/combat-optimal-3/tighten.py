import refine3 as r
from refine3 import *
class Extended(Correct):
    def follow(self,k,p,depth):
        if depth==3 and p==('B0','R')and k[0][1]>=41 and k[4]==0:depth=9
        if depth==3 and p==('E',)and k[0][3]==2 and k[3]==0:depth=9
        return super().follow(k,p,depth)
def bestfile(i,a):
    f=OUT/f'tight/{cell(i,a)}.gz'
    return f if f.exists()else finalfile(i,a)
if __name__=='__main__':
    l=Lab()
    if sys.argv[1]=='spin':
        r.Correct=Extended;r.decision=extra_file;r.extra_file=lambda i,a:OUT/f'tight/{cell(i,a)}.gz'
        r.improve(4,22,l)
    else:r.improve(7,4,l)
    l.close()
