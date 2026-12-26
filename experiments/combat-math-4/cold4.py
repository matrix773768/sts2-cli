"""One cold reader. Native tape first, then check every completed plan from a clean cache."""
from chain4 import *
def prefix_check(p,m,r):
    if 'inp'in r:
        inp=r['inp'];tape=r['tape']
    else:
        inp=req(int(r['name']),7,1);tape=read(Z3/f"main/{r['name']}.gz")['prefix']
    seq=p(**inp,actions=tape);g=live3.assemble(seq[0]);s=g.init;hp=64
    for f,nf in zip(seq,seq[1:]):
        act=next(a for a,i in check.compare(g,s,m,f).items()if i==nf['index'])
        s,c,w,d=check.audit_edge(g,s,act,m,hp,nf);hp-=c
    assert hp==r['hp']and raw(live3.pack(g,s))==raw(r['st'])
    return inp,tape,seq[-1],g,s
def show_root(p,m,r,arms):
    inp,tape,f,g,s=prefix_check(p,m,r);results=[]
    for path in arms:
        if results:f=p(**inp,actions=tape)[-1]
        before=sha(raw(f));hp=r['hp'];z=s;steps=[]
        for j,code in enumerate(path):
            acts=check.compare(g,z,m,f)
            [(a,idx)]=[(a,i)for a,i in acts.items()if live3.encode(g,a)==code]
            nf,=p(actions=[idx]);z,c,w,d=check.audit_edge(g,z,a,m,hp,nf)
            assert 0<w<=d and (j==len(path)-1)==(code in (6,13)or z is None)
            steps.append([idx,a,c,w,d,sha(raw(nf))])
            hp-=c;f=nf
        results.append(dict(path=path,at=before,steps=steps))
    return results
def cold():
    z=locked4();p=Probe('g3');u=live3.X('x2');plans={a:Chain(a)for a in ['D2','C1']}
    rows=[];roots=[]
    try:
        for r in read(Z4/'roots.gz'):
            n=r['name'];paths=[]
            for file in sorted((Z4/'runs').glob(f'*/{n}-*.gz')):
                a=read(file)['pilot']['path']
                if a not in paths:paths.append(a)
            rep=show_root(p,u.large,r,paths);roots.append(dict(name=n,candidates=rep))
            print(n,len(rep))
        put4('moves.gz',roots)
        for j,pt in enumerate(z['plan']):
            y=read(Z4/f'pairs/{j}.gz')
            assert y['pt']==pt and y['inp']==req(pt['s'],pt['i'],pt['cell'])
            out={};item=dict(**pt);sig=set()
            for a,v in y['runs'].items():
                ok=reader3.check_x(p,u,y['inp'],v,CFG);sig.add(ok['init'])
                wins=0;attempts=0
                for part in v['row']['parts']:
                    [q]=part['tries']
                    test=plans[a].plan(part['root'],v['row']['mask'],2,part['hp'],2000000,2,True)
                    assert test['path']==q['path']and abs(q['v']-test['v'])<1e-10
                    attempts+=q['fallback'];wins+=bool(q['trigger'])
                item.update({a:ok['loss'],a+'_cpu':ok['cpu'],a+'_steps':ok['steps'],a+'_dead':ok['dead'],a+'_quotes':len(v['row']['parts']),a+'_fallback':attempts})
                if a=='C1':item['active']=wins
                out[a]=ok
            assert len(sig)==1
            item['init']=sig.pop();item['saving']=item['D2']-item['C1']
            l,r=[y['runs'][a]['row']for a in ('D2','C1')]
            def compact(t):return {a['at']:show(a['tries'][0]['path'])for a in t['parts']}
            ll=compact(l);rr=compact(r);idx=next((k for k in ll if ll[k]!=rr.get(k)),None)
            item.update(first=idx if idx is not None else '',shallow=ll.get(idx,''),local=rr.get(idx,''),status='FULL')
            print(item['s'],item['saving'],item['first'],item['shallow'],item['local'])
            rows.append(item);put4(f'cold/{j}.gz',out)
    finally:
        p.close();u.close()
        for t in plans.values():t.close()
    table(D4/'PAIRS.csv',rows)
if __name__=='__main__':cold()
