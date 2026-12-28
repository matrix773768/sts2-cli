"""Read the unmodified TREE-2 v35p and NNUE-5 servers on each frozen first root."""
from repair3 import *
from types import SimpleNamespace
def main():
    check();pins()
    d=Z/'v35p'
    ref=d/'full.exe'
    assert digest(ref)==get(d/'build.json')['binary']
    data=get('roster.gz')['data']
    tally=Counter()
    with subprocess.Popen([ref,G1],stdin=-1,stdout=-1)as h,serve('net3')as p:
        try:
            for group in release.GROUPS:
                for i,r in enumerate(data[group]):
                    f=get(stored(group,i))
                    g=SimpleNamespace(code=r['code'],init=r['state'])
                    for svc,a,name in [(h,'E','v35p'),(p,'E','net3.E'),(p,'M','net3.51'),(p,'m','net3.173')]:
                        z=vine(svc,g,g.init,a)
                        assert z==f[a],(group,i,name,[k for k in z if z[k]!=f[a][k]])
                        tally[name]+=1
                        tally[name+'.candidates']+=len(z['F'])
        finally:h.stdin.close()
        assert h.wait()==0
    assert tally['v35p']==112
    print(tally)
    save('audit/servers.json',dict(counts=tally,tree2=digest(ref),nnue5=digest(B/'math/net3/serve.exe')))
if __name__=='__main__':main()
