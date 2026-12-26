"""Read registered openings in order. Parent blockers remain in force outside the target."""
from lock6 import *
def scan():
    locked()
    prev=read(Z5/'quotes/b1-all.gz')
    out=[];counts=Counter()
    with worker('b1')as u:
        for (r,f),o in zip(stream(),prev,strict=True):
            b=set(o['domain']['blocks'])
            assert o['rank']==r['rank']and sha(raw([r['entry'],r['donor']]))==o['key']
            row=dict(rank=r['rank'],key=o['key'],scope='legacy'if not b else 'target'if b<=SRC else 'other',blocks=sorted(b))
            out.append(row)
            if b and not b<=SRC:continue
            t=clock2(u)
            if not b:g=BoundGame(f)
            else:
                z=final_barriers(r,f)
                if z:row.update(blocks=z);continue
                try:
                    g=Game6(f);assert g.gen
                except wide1.EXCEPTIONS as e:
                    last=traceback.extract_tb(e.__traceback__)[-1]
                    row.update(blocks=['binding.'+last.name],error=[last.lineno,str(e)[:200]])
                    continue
                fullpool(u,g)
            row.update(static=True,classes=len(g.data))
            v=compare(g,g.init,u,f)
            row.update(menu=sha(raw(sorted(v.items()))),legal=len(v),blocks=[])
            if not b:assert row['menu']==o['domain']['menu']
            q,m=u.plan(g,g.init,1)
            assert q['path'][0]in v
            row.update(quote=q,reps=len(m),**cost2(t,clock2(u)))
            if not b:
                old=o['quote']
                row['diff']=[k for k in old if k!='ns'and old[k]!=q[k]]
                counts.update(row['diff'])
            counts[(row['scope'],r['room'])]+=1
            if len(out)%500<3:print(len(out),counts)
    assert len(out)==8192
    print(counts,Counter(k for v in out if v['scope']=='target'for k in v['blocks']))
    save('scan.gz',out)
if __name__=='__main__':scan()
