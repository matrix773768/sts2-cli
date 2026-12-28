"""T4..8, switch one public decision on the frozen prefix. No re-use unless exact state + same actor."""
from matron_shift import *
from math import prod
from matron_report import roots
BASE_DIR='mat-cover'
ARMS={'Press':'Rotate','Rotate':'Press'}
def input_data(a,t):
    q=get(f'{BASE_DIR}/{a}/{t}.gz')
    assert q['n']==len(q['rows']) and q['total']==sum(v[1]for v in q['rows'])==receipt(a,t)[7]
    return q['rows']
def more(dst='mat-swap',workers='4',cap='1500',late='10000',rounds='4,5,6,7,8'):
    count=int(workers)
    keep(dst+'/plan.json',dict(cap=int(cap),late=int(late),source=get(BASE_DIR+'/plan.json'),
      actor=pin(executable('v50')),reason='Identical prefix + exactly one substitution + win-optimal continuation. Other unknown responses bounded.'))
    with ExitStack()as stack:
        pool=[stack.enter_context(service('v50'))for n in range(count)]
        tp=stack.enter_context(ThreadPoolExecutor(count))
        def run(i):
            return [[k,one(pool[i],cfg,v['initial'],{},data[k][0])]for k in todo[i::count]]
        for t in map(int,rounds.split(',')):
            for a,b in ARMS.items():
                cfg,v=expand(b)
                assert v['initial']==expand(a)[1]['initial']
                data=input_data(a,t)
                nm=f'{dst}/{a}/{t}.gz'
                ids=[i for i,r in enumerate(data)if r[4]is None]
                todo=ids[:int(late if t==8 else cap)]
                sample=[i for i,r in enumerate(data)if r[4]is not None][::701]
                todo+=sample
                print(a,t,'missing',len(ids),'work',len(todo),'recheck',len(sample),flush=True)
                if (OUT/nm).exists():ys=get(nm)
                else:ys=sorted(r for g in tp.map(run,range(count))for r in g)
                assert [i for i,q in ys]==sorted(todo)
                for i,q in ys:
                    if data[i][4] is not None:assert data[i][4]==q
                keep(nm,ys)
def solve(dst='mat-swap',mode='table',rounds='4,5,6,7,8'):
    info=get(dst+'/plan.json')
    assert info['actor']==pin(executable('v50'))
    d,opt,_,law,_=roots();best=opt['win'][0]
    exe=OUT/'ml8/proof.exe';assert pin(exe)==get('ml8/proof.json')['exe']
    out=[];cases=[]
    with subprocess.Popen([exe,'22','ask'],cwd=exe.parent,stdin=-1,stdout=-1)as p:
        try:
            p.stdin.write(root());p.stdin.flush()
            for buf in p.stdout:
                if buf.startswith(b'PRICE'):break
            for t in map(int,rounds.split(',')):
                den=prod(law[t:])
                for a,b in ARMS.items():
                    data=input_data(a,t)
                    supplied=get(f'{dst}/{a}/{t}.gz')
                    common=sum(r[4]is not None for r in data)
                    for k,y in supplied:
                        assert data[k][4]is None or data[k][4]==y
                        data[k][4]=y
                    f=receipt(a,t)
                    w=base=miss=added=lost=good=bad=changed=over=0
                    top=[]
                    for s,u,r,c,z in data:
                        m,rem=divmod(r,den)
                        assert m and not rem
                        msg=f'{t} {s} {c[0]}' + (f' {z[0]}' if z else '')
                        p.stdin.write((msg+'\n').encode());p.stdin.flush()
                        label=p.stdout.readline().split()
                        assert label[0]==b'LABEL'
                        q,h,_,x,_,*pair=map(int,label[1:])
                        assert den==q and m*h==u and 0<=x<=h
                        base+=m*x
                        if not z:
                            assert not pair
                            miss+=u;over+=1;continue
                        y,_=pair
                        assert 0<=y<=h and (c[0]!=z[0]or x==y)
                        w+=m*y
                        added+=m*max(y-x,0);lost+=m*max(x-y,0)
                        changed+=c[0]!=z[0];good+=y>x;bad+=y<x
                        if y!=x:
                            item=dict(prefix=a,t=t,swap=b,hero=s.split()[123],foe=s.split()[3],
                                hand=' '.join(str(i)for i in range(9)for _ in range(int(s.split()[0])>>(8*i)&255)),
                                state=sha(raw(list(map(int,s.split())))),mass=r/d,chosen=path(c[0]),alternative=path(z[0]),
                                quote=c[1]/1e9,alt_quote=z[1]/1e9,win=x/den,alt_win=y/den,best=h/den,impact=m*(y-x)/best)
                            if not top:top=[item,item]
                            if item['impact']<top[0]['impact']:top[0]=item
                            if item['impact']>top[1]['impact']:top[1]=item
                    assert base==f[8] and w+miss<=f[7] and w<=base+added-lost<=w+miss
                    cases+=top
                    out.append(dict(prefix=a,t=t,swap=b,states=len(data),shared=common,unpriced=over,changed=changed,better=good,worse=bad,
                        before=f[7],base=base,lower=w,upper=w+miss,best=best,den=d,base_keep=base/f[7],lo_keep=w/f[7],hi_keep=(w+miss)/f[7],
                        delta_lo=(w-base)/best,delta_hi=(w+miss-base)/best,gained=added/best,lost=lost/best))
                    print(a,t,len(data),common,over,base/f[7],w/f[7],(w+miss)/f[7],(w-base)/best,(w+miss-base)/best,flush=True)
                    del data
            p.stdin.write(b'quit\n');p.stdin.flush()
            assert p.stdout.readline().startswith(b'V false ')and not p.wait()
        finally:
            if p.poll()is None:p.kill()
    for name,items in [('SWITCH',out),('TIP',cases)]:
        file='MATRON-'+name+'.csv'
        if mode=='table':table(file,items)
        if mode=='verify':
            saved=list(csv.DictReader((DOC/file).open(encoding='utf8')))
            assert saved==[{k:str(v)for k,v in z.items()}for z in items]
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
