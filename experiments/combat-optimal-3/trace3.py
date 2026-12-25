"""Read-only reconstruction of a single retained native sample."""
from tighten import *
def main():
    i,a,s=map(int,sys.argv[1:4]);lab=Lab();n=seed(s,i,a)
    for r in read(bestfile(i,a)):
        if r['master']!=s:continue
        arm=r['arm'];src=read(rawfile(i,a,s))[arm];f=lab(seed=n,init=True,actions=src['tape'])
        assert sha(raw(f))==r['digest'];print(n,arm,r['root'],r['loss'],r['win'])
        for p in r['log']:
            g,h,b,e,d=p['start'];off=p['off']
            print(p['turn'],hand(h),hand(b),e,d,src['tape'][off:off+len(p['act'])],p['act'],p['ties'],p['value'],p['Q'],p['pool'],p['score'],p['top'])
    lab.close()
if __name__=='__main__':main()
