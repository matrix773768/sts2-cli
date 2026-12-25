from play3 import *
def run(tag):
    folder=K/'pilot'/tag;host.boot(folder);lab=Lab()
    for i,a in [(0,a) for a in (1,7,10,19,25,27)]+[(4,22),(7,0),(7,1),(7,2),(7,4)]:
        for s in (501,502):
            f=lab.start(seed(s,i,a));r=one(lab,s,rid(origin(i,a,f)),i,a,s%2)
            for arm in 'PW':
                c=Counter();n=r[arm]['world'];replay(n,lab(seed=n,init=True,actions=r[arm]['tape']),c)
            put(folder/f'{s}-{cell(i,a)}.gz',r)
            print(i,a,s,*[(r[arm]['end'],round(r[arm]['time']['wall'],2))for arm in 'PW'],flush=True)
    put(folder/'cfg.json',[host.bb.config('P'),host.bb.config('RC')]);lab.close()
if __name__=='__main__':run(sys.argv[1])
