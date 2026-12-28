"""Replay complete conditional laws from action bytes, without the planner.
For source-mixed paths, sum rational mass and weighted post-prefix charges
before comparing a merged atom. The full generation catalogues have their
own census. Only non-catalogue opening edges are sampled for this check.
"""
from hardrun import observe
from tnenv import *
from puretree import prob,close
from types import SimpleNamespace
from fractions import Fraction

def process(u,t):
    g=SimpleNamespace(**t['header']);v=t['data'];tracks=defaultdict(list)
    for q in v.get('O',[]):tracks[q[0],q[1]].append(q)
    states={tuple(r[5:]):r[:5]for r in v['K']}
    rows=[];tested=0;limit=0
    for i,j,word,size,spent,*_ in v['F']:
        if (i,j)not in tracks:continue
        if (i and tested>=9)or len(tracks[i,j])>640:continue
        start=tuple(v['P'][i][1:])
        # Potion offer and auto-generation menus can exceed the raw wire cap.
        if any(x in (28,29,51,52)for x in (start[29],start[161])):continue
        if i:tested+=1
        stage=[(start,word,size,spent,Fraction(1),0,0)]
        result=Counter();fee=Counter();moves=0;forced=0;fixed=0;passed=0
        while stage:
            s,c,n,debit,p,bill,depth=stage.pop()
            assert depth<48
            cut=0
            for k,a in enumerate(c.to_bytes(n,'little')):
                if (a==82 and s[29] in(28,29,51,52))or (a==87 and s[161] in(28,29,51,52)):
                    raise ValueError('unexpected generation offer')
                assert a in u.menu(g,s)
                cost,draw,turn,d,items=u.step(g,s,a)
                assert d==sum(num for num,_ in items)
                cut+=cost;moves+=1
                if k<n-1:
                    assert not draw and not turn and len(items)==1 and items[0][0]==d
                    s=items[0][1]
            assert cut==debit
            for num,state in items:
                if not num:continue
                where,kind,path,length,amount=states[state]
                passed+=1
                weight=p*Fraction(num,d)
                if kind in (1,2):
                    menu=u.menu(g,state)
                    if kind==1:forced+=1
                    else:fixed+=1
                    assert path%256 in menu
                    stage.append((state,path,length,amount,weight,bill+amount,depth+1))
                else:
                    assert kind in(3,4,5,6)
                    if kind in (5,6):
                        assert length==1 and path in u.menu(g,state)
                        if kind==5:forced+=1
                        else:fixed+=1
                    result[where]+=weight;fee[where]+=weight*bill
        assert sum(result.values())==1 and len(result)==len(tracks[i,j])
        for q in tracks[i,j]:
            x=q[11];assert x in result
            close(prob(q),float(result[x]),1e-11)
            close(q[5],float(fee[x]/result[x])*1e9,1.1)
        rows.append(dict(root=int(i==0),node=i,j=j,atoms=len(result),post=float(sum(fee.values())),steps=moves,generated=passed,forced=forced,policy=fixed))
    return rows
def check(which='old'):
    out=[]
    rows=sorted((OUT/'cold/raw').glob('*.gz'))
    with observe('v32'if which=='old'else'v35')as u:
        for f in rows:
            if f.stem.startswith('new-')!=(which=='new'):continue
            t=get(f);guard()
            print(f.stem,flush=True)
            q=process(u,t)
            out+=[dict(key=t['key'],**v)for v in q]
    print('checked',len(out),{k:sum(r[k]for r in out)for k in ['atoms','steps','generated','forced','policy','post']})
    assert out
    table('LAWS-'+which.upper()+'.csv',out)
if __name__=='__main__':check(*sys.argv[1:])
