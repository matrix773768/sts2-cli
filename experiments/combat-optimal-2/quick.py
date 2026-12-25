from native2 import *
import host
def pilot():
    path=K/'pilot'/sys.argv[1]
    host.boot(path)
    for i,a in [(0,k)for k in range(13)]+[(7,0),(6,1),(4,10)]:
        s=seed(3,i,a)
        for label in ('P','W'):
            w,z=host.play(s,label)
            put(path/f'{s}-{label}.gz',dict(world=w,perf=z))
            print(i,a,label,round(z['wall'],3),w['status'],len(w['tape']),flush=True)
    put(path/'cfg.json',[host.bb.config('P'),host.bb.config('RC')])
if __name__=='__main__':pilot()
