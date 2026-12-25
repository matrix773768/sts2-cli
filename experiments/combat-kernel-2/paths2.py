"""Locate shortest original unresolved branches, with actual condition and preceding menu."""
from bcold2 import *
def audit():
    out={};examples=[]
    for row in load(K/'reverse/review.json'):
        a=load(K/'reverse'/(row['case']+'.gz'))['world']['search_log'][0];t=a['enumeration']
        m=t['order_checks'];assert m[1]+m[2]==m[3]+m[4]==m[5]*3
        o=dict(order=m,fail=t['fail'],samples=t['examples'],shortest={},levels=collections.Counter(),choices=0)
        if any(t['fail']):
            z=F.parse(t);err=collections.Counter()
            def visit(u,trail):
                if u.code is not None:
                    if u.code<0:
                        k=str(-u.code);err[k]+=u.n
                        old=o['shortest'].get(k)
                        if old is None or len(old['at'])>len(trail):
                            o['shortest'][k]=dict(at=trail,group=u.n,first=(u.mask&-u.mask).bit_length()-1)
                    return
                for i,kids in u.edges.items():
                    o['levels'][str(len(trail)+1)]+=u.n
                    if 'Choice'in u.labels[i]:o['choices']+=u.n
                    for child in kids:
                        visit(child,trail+[[i,u.labels[i],u.turn,u.hp,u.enemy]])
            visit(z,[])
            assert [err[str(k)]for k in range(8)]==o['fail']
            print(row['case'],[v['at']for v in o['shortest'].values()],flush=True)
        out[row['case']]=o
    save(K/'prefixes.json',out)
if __name__=='__main__':audit()
