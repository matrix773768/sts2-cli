"""Visit distribution of the first certified move. Independent primitive replay."""
from independent import *
def tail():
    sys.path.insert(0,str(E.parent/'combat-optimal-3'))
    import rules3 as op
    lines=[]
    for c in range(1,16):
        i,a,hps=config(c)
        z=server(c,6,'tail,A2')
        prob=collections.defaultdict(float)
        store={}
        try:
            todo=collections.defaultdict(float)
            for hp,x in hps.items():todo[op.state(i,[hp]),op.deck(a),0,0]+=float(F(x['weight']))
            for turn in range(1,17):
                after=collections.defaultdict(float)
                for (g,b,done,changed),w in todo.items():
                    draw,den=op.draws(a,0,b)
                    for h,r,n in draw:
                        t=public(g,h,r,3,0)
                        if t not in store:store[t]=ask(z,t)
                        v,base=store[t];p=w*n/den;first=done;diff=changed
                        if v[4]=='9'and not done:
                            first=1;prob[turn,'coverage']+=p
                        if v[0]!=base[0] and not changed:
                            diff=1;prob[turn,'changed']+=p
                        seq=tuple({'b':'B0','d':'D','s':'S0','h':'H0','e':'E'}[x]for x in v[0])
                        paid,outs,k,l=op.boundary(a,g,h,r,3,0,seq)
                        assert paid==int(v[1]) and len(seq)==l
                        prob[turn,'paid']+=p*paid
                        for _,y,b2,_,_,_,m in outs:after[y,b2,first,diff]+=p*m/k
                todo=after
                lines.append(dict(cell=c,turn=turn,first_cert=prob[turn,'coverage'],first_change=prob[turn,'changed'],paid=prob[turn,'paid']))
                if not todo:break
            assert not todo
            expected=next(float(x['loss'])for x in rows(D/'RESULTS-M.csv') if int(x['cell'])==c and x['mode']=='tail')
            assert abs(sum(x['paid']for x in lines if x['cell']==c)-expected)<1e-8
            print(c,len(store),round(expected,5),flush=True)
        finally:close(z)
    save(D/'TAKEOVER.csv',lines)
if __name__=='__main__':tail()
