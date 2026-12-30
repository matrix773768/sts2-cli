"""Public-segment binding to the archived OPTIMAL-4 adapter. No solver sees a seed."""
from matrix import *
from history import encode
def cold():
    from build import adapters
    adapters()
    rust=TOOL/'rustc.exe'
    env=dict(os.environ,FRONT_BUILD=str(W.resolve()))
    args=['--edition=2021','-O','-C','overflow-checks=on']
    if rust.exists():
        env['PATH']=str(TOOL)+os.pathsep+env['PATH']
        args+=['-C','linker='+str(next(TOOL.parent.rglob('*gcc.exe')))]
    else:rust='rustc'
    subprocess.run([rust,*args,E/'observe.rs','-o',W/'observe.exe'],check=True,env=env)
def server(c,budget,modes='clock',detail=False):
    i,a,_=config(c)
    return subprocess.Popen([W/'observe.exe',str(i),str(a),str(budget),modes]+(['details'] if detail else []),stdin=-1,stdout=-1,text=True)
def ask(z,s):
    z.stdin.write(' '.join(map(str,s))+'\n');z.stdin.flush()
    reply=z.stdout.readline().strip()
    assert reply
    return [x.split(':')for x in reply.split()]
def close(z):
    z.stdin.close();assert z.wait()==0
def native():
    sys.path.insert(0,str(E.parent/'combat-optimal-4'))
    import delta as op
    assert sha(op.native())=='6d781fdde2b200cd6f0d167156ddd83ef25c38c29ebabcdb3eaebafe8b89711c'
    actions={'s':'S0','b':'B0','h':'H0','d':'D','r':'R','e':'E'}
    evidence=[];details=[]
    for c in range(24,30):
        i,a,_=config(c);i=0 if i==5 else 4
        seeds=[int(r['s'])for r in rows(op.D/'NATIVE.csv')if int(r['i'])==i and int(r['a'])==a and r['arm']=='P'][:2]
        assert len(seeds)==2
        for m in seeds:
            for budget in (4,7):
                n=op.seed(m,i,a)
                lab=op.Lab()
                z=server(c,budget)
                try:
                    f=lab.start(n);seq=[f];tape=[];paths=[]
                    g,h,b=op.see(a,f,[op.origin(i,a,f)],op.deck(a));e=3;d=0
                    while True:
                        s=encode((g,list(h),list(b),e,d),0)[:-1]
                        [(word,pay,x,draw,_,q)]=ask(z,s)
                        paths.append(word)
                        ys=[actions[k]for k in word]
                        cost,outs,den,count=op.boundary(a,g,h,b,e,d,ys)
                        assert cost==int(pay) and count==len(ys)
                        before=g[1]
                        details.append(dict(cell=c,m=m,end=budget,step=len(paths),public=s,word=word,cost=cost,quote=q,den=den))
                        for act in ys:
                            idx=f['menu'].index(act);tape.append(idx)
                            f,=lab(actions=[idx]);seq.append(f)
                        if 'board'not in f:break
                        assert outs
                        e,d=outs[0][4:6]
                        if outs[0][0]:g,h,b=op.see(a,f,[r[1]for r in outs],b)
                        else:
                            h=op.counts(f['board']['hand']);b=op.counts(f['board']['bag'],True)
                            [g]=[v[1]for v in outs if v[2:4]==(b,h)]
                        assert int(x)==before-g[1]
                    ctr=collections.Counter()
                    root,loss,hist=op.replay(n,seq,ctr)
                    assert len(hist)==len(paths)
                    assert seq==lab(seed=n,init=True,actions=tape)
                    evidence.append(dict(cell=c,master=m,budget=budget,win=ctr['win'],death=ctr['death'],paid=loss,steps=len(tape),segments=len(paths),tape='.'.join(map(str,tape)),path=' '.join(paths),reveals=ctr['reveal'],intents=ctr['intent'],shuffles=ctr['shuffle'],digest=op.sha(op.raw(seq))))
                finally:close(z);lab.close()
        print('lab',c,flush=True)
    save(D/'NATIVE.csv',evidence);save(W/'native-steps.csv',details)
if __name__=='__main__':cold();native()
