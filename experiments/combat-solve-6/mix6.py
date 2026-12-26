"""Short conditional paths in isolated native fixtures, not completed combats."""
from tests6 import *
def test(tag):
    parent6();p=Probe('g3');done=[];errors=[]
    try:
        with worker(tag) as u:
            for v in read(Z/'lead.gz')['arms']:
                if v['source']!='potion':continue
                for j in range(4):
                    inp=copy.deepcopy(v['inp']);z=inp['control']
                    z['add']=[['Anger',0],['SetupStrikeCard',0],['MoltenFist',0],['Unrelenting',0]]
                    if j==0:z.update(potions=['AttackPotion','BlockPotion'],relics=['BeltBuckle'])
                    if j==1:z.update(potions=['EnergyPotion','AttackPotion'],relics=['StrikeDummy','PaperPhrog','Vajra'])
                    if j==2:z.update(potions=['AttackPotion','EnergyPotion'],enc='VINE_SHAMBLER_NORMAL')
                    if j==3:z.update(potions=['AttackPotion','VulnerablePotion'],enc='CORPSE_SLUGS_NORMAL')
                    try:
                        path=exercise(p,u,inp,v,j)
                        done.append(dict(inp=inp,case=j,card=v['name'],path=path))
                    except Exception:
                        tb=sys.exc_info()[2];attr={}
                        while tb:
                            if tb.tb_frame.f_code.co_name in ('take','exercise'):attr.update(tb.tb_frame.f_locals)
                            tb=tb.tb_next
                        err=dict(case=j,inp=inp,card=v['name'],error=traceback.format_exc()[-1800:],**{k:attr.get(k)for k in ('tape','f','nf','s','a')})
                        errors.append(err)
                        if sum(1 for t in errors if t['case']==j)<=2:print(j,v['name'],err['error'][-410:])
                        if u.p.poll()is not None:raise
    finally:p.close()
    print('ok',Counter(t['case'] for t in done),'errors',Counter(t['case']for t in errors))
    save('mix/'+tag+'.gz',dict(ok=done,errors=errors))
def exercise(p,u,inp,v,j):
    tape=[];e=[]
    f,=p(**inp);g=Game6(f);s=g.init
    def take(a):
        nonlocal f,s
        b=f['board'];i=compare(g,s,u,f)[a];tape.append(i)
        nf,=p(actions=[i])
        y,c,w,d=edge(g,s,a,u,b['hp'],nf)
        if y:compare(g,y,u,nf)
        e.append([a,i,c,w,d,sha(raw(nf))])
        f,s=nf,y
    if j==2:
        take(0);take(0)
    if j==3:take(87 if 'EnergyPotion'in inp['control']['potions']else 94)
    def hit():
        q=compare(g,s,u,f)
        at=[k for k in q if 1<=k<=64 and g.data[(k-1)//4][3]]
        if at:take(at[0])
    hit()
    take(82 if j!=1 else 87)
    assert offered(f['board'])[v['pick']]==ids([v['name']])[0]
    take(98+v['pick'])
    if j!=3:take(82)
    q=compare(g,s,u,f)
    opts=[k for k,i in q.items()if i in playcard(f,v['name'])]
    if opts:
        take(next((i for i in opts if i>=88),opts[0]))
        if s and f['board']['choice']:take(next(iter(compare(g,s,u,f))))
    if s:take(0)
    return e
if __name__=='__main__':test(sys.argv[1])
