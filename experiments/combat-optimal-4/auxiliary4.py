from lower4 import *
from verify4 import force,pathkey
def partial(i,a,y):
    t=y['t'];tag=ltag(a,t)
    f=K/f'low-final/{cell(i,a)}/d{t:02}.json'
    if f.exists():return read(f)
    z=Reverse(tag);row=z.cell(a,roots(i),t);z.close()
    assert row['v']=={k:l for k,(l,u,m)in y['v'].items()}
    row.update(parent=sha(raw(y)),t=t,engine=tag)
    put(f,row);print(tag,i,a,t,round(row['wall']/1e9),round(row['peak']/1e6),now(),flush=True)
    return row
def combine_proofs(i,a,y,p):
    out=K/f"review/{cell(i,a)}/d{y['t']:02}.json"
    if out.exists():return
    force(i,a)
    top=read(pathkey(i,a));assert top['source']==hashfile(proof(i,a))
    u=read(proof(i,a))['roots']
    assert p['parent']==sha(raw(y))
    v={k:[p['v'][k],u.get(k,'inf')]for k in y['v']}
    assert v=={k:b[:2]for k,b in y['v'].items()}
    put(out,dict({k:b for k,b in p.items()if k not in ['counts','v']},stats=p['counts'],method='independent lower + forced',v=v))
def independent_ends(i,a,both=True):
    y=composed(i,a)[-1]
    assert not gap(y)
    p=partial(i,a,y)
    if both:
        while not proof(i,a).exists():time.sleep(12)
        combine_proofs(i,a,y,p)
if __name__=='__main__':independent_ends(int(sys.argv[1]),int(sys.argv[2]),'split'not in sys.argv)
