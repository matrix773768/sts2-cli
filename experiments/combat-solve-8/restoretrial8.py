
"""Back-to-back DEVelopment comparison. References enter only after the quotes."""
from roll8 import *
from inter8 import subject
def run(tag,label,arms):
    preflight()
    rows=read(Z/'stops/stops21.gz')['stops']
    samples=read(Z/'proof/checked-rival25.gz')['rows']
    out=[]
    with worker8(tag)as u:
        for row in samples:
            i=row['i'];v=rows[i];g,s=subject(v)
            group={}
            for a in arms:
                q,_=quote(g,s,u,a,0);group[a]=q
                assert not q['inner_open']
                if a=='j':assert q['path']==v['path']
                else:
                    assert q['roots']==group['j']['roots'] and q['choices']==group['j']['choices']
                    assert q['replay']['initial']==group['j']['best']
                print(i,a,q['path'],q['inner'],round(q['ns']/1e6,2),q.get('replay',{}))
            out.append(dict(i=i,key=v['id'],rank=v['rank'],results=group,alternate=row['prefix']))
    save(f'study/{label}.gz',dict(tag=tag,rows=out))
if __name__=='__main__':run(*sys.argv[1:])
