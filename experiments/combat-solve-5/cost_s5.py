"""Counterbalanced, same six legacy entrances, all endpoints replayed."""
from batch_s5 import *
from fixed_s5 import locked5
def measure():
    locked5();rows=panel()[:6];data=actual(rows);measures=[]
    ref=[read(Z/f"final/b1/{r['case']}.gz")['D']for r in rows]
    lab=Host()
    try:
        for i,order in enumerate([['r4','b0','b1'],['b0','b1','r4'],['b1','r4','b0']]):
            for tag in order:
                with service(tag)as u:
                    def admission():
                        for r in rows:
                            f=data[r['entry']]['f']
                            if tag=='r4':assert assess(u,r,f)[0]!='deny'
                            else:
                                v,g=enter(f,u,tag);assert v['static']
                                verify_menu(f,g,u,v);assert not v['blocks']
                        return len(rows)
                    admission()
                    a=timed(u,admission,12)
                    roots=[]
                    for r,z in zip(rows,ref,strict=True):
                        g=fresh(data[r['entry']]['f'],tag);j=0
                        for q in z['quotes']:
                            s=tuple(map(int,z['states'][j]['state']));j+=len(q['path'])
                            p,_=u.plan(g,s,1)
                            assert dict(p,ns=0)=={**{k:v for k,v in q.items()if k!='real_outside'},'ns':0}
                            roots.append((g,s))
                    def quotes():return sum(u.plan(g,s,1)[0]['edges']for g,s in roots)
                    b=timed(u,quotes,4)
                    c=[]
                    for r,z in zip(rows,ref,strict=True):
                        v=record(lab,u,r,data[r['entry']],1,lambda f:fresh(f,tag))
                        assert 'error'not in v and signature_ss(z)==signature_ss(v)and z['terminal']==v['terminal']
                        c.append(dict(cpu=v['cpu'],wall=v['wall'],physical=v['physical'],worker=v['after'][2]-v['before'][2],proof=sha(raw(v['full']))))
                    print(i,tag,round(a['wall']/12e6,1),round(b['wall']/4e6,1),sum(x['wall']for x in c)//1000000)
                    measures.append(dict(round=i,tag=tag,static=a,quote=b,roots=len(roots),full=c))
    finally:lab.close()
    save('perf.gz',measures)
if __name__=='__main__':measure()
