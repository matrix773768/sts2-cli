"""Ablate on identical public queries, then change one budget on two costly build cases."""
from runset3s import *
from read_ss import native
def main():
    rows=locked();data=actual(rows);out=[]
    lab=Host();parent=Dual('final');add_codes()
    try:
        for r in rows:
            x=data[r['entry']];rank=r['rank']
            assert math5.KINDS[118:]==[]
            gap,_,_=classify(x['f']);assert gap==r['remaining']
            test=dict(rank=rank,blocked=gap,compared=0)
            if not any(t.startswith('card.')for t in gap):
                g=Extended(x['f']);z=read(Z3s/f'run/{rank}.gz')['U'];j=0
                for q in z['quotes']:
                    state=tuple(map(int,z['states'][j]['state']))
                    alt,_=parent.plan(g,state,0)
                    assert alt=={k:v for k,v in q.items()if k not in ('real_outside','ns','uses')},(rank,j)
                    j+=len(q['path']);test['compared']+=1
                assert j==len(z['states'])
            out.append(test)
        put3s('disabled.gz',out)
        print('old U comparable',sum(bool(t['compared'])for t in out),sum(t['compared']for t in out))
        for r in rows:
            if r['rank']not in ('25362','3634'):continue
            assert r['part']=='build'
            u=U3('prod')
            try:
                x=data[r['entry']];z=record(lab,u,r,x,1,width=8)
                show(z)
                if 'error'not in z:native(lab,r,x,z,'D')
                put3s(f"sensitivity/{r['rank']}.gz",z)
            finally:u.close()
    finally:parent.close();lab.close()
if __name__=='__main__':main()
