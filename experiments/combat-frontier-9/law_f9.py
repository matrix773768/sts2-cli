"""Independent public-stock law. Verify witnesses, residual inventory, mass and strata.
Use physical combination counts, not agreement on a neural quotation."""
from supply9 import *
from functools import lru_cache
import math
def physical(q,num):
    labels=len(q['pool'])
    cards=lambda b:[k for k,c in enumerate(wire.counts(b,labels))for _ in range(c)]
    middle=cards(q['bag']);top=list(q['top']);bottom=list(q['bottom'])
    for i in top+bottom:middle.remove(i)
    fixed=top[:num];top=top[num:]
    if len(fixed)+len(middle)<=num:
        fixed+=middle;middle=[]
        take=num-len(fixed);fixed+=bottom[:take];bottom=bottom[take:]
        if len(fixed)<num:
            middle=cards(q['active'])
            for i in fixed:
                if not (q.get('vanish',0)&(1<<(6*i))):middle.remove(i)
    left=min(num-len(fixed),len(middle))
    residual=wire.pack(top+middle+bottom)
    return fixed,middle,left,residual,wire.order(top),wire.order(bottom)
def rank(q,j):
    c=q['pool'][j]
    dmg=c.hit*c.count
    val=dmg+c.block+8*c.draw+8*c.pin+6*c.power+4*c.expose+dmg*(c.area and q['hp'][1]>0)
    return (val if c.cost<=q.get('energy',3) else 0,c.block-dmg,-c.cost,tuple(c),bool(q.get('vanish',0)&(1<<(6*j))))
def sample(proc,q,draw,amount=5):
    raw=wire.line(pressure=[(0,0,0,0,0)],**q,mode='deal',extra=(amount,),samples=draw)
    proc.stdin.write(config(raw,(draw,)*4).encode());proc.stdin.flush()
    out=[]
    while True:
        line=proc.stdout.readline().split()
        assert line
        if line[0]==b'.':return out
        assert line[0]==b'D'
        h,b,t,u=map(int,line[1:5]);out.append((h,b,t,u,float(line[5])))
def law(proc,q,amount=5):
    fixed,bag,left,res,top,bot=physical(q,amount)
    length=len(q['pool']);fix=wire.pack(fixed)
    share=Counter(bag);N=len(bag);lead=max(share,key=lambda j:rank(q,j)) if share else 0
    den=math.comb(N,left)
    present=lambda j:1 if j in fixed else float(1-F(math.comb(N-share[j],left),den))
    law0=sample(proc,q,2,amount);law1=sample(proc,q,116,amount)
    row=dict(N=N,count=den,lead=lead,fixed=len(fixed),true=present(lead))
    for arm,vals in enumerate((law0,law1)):
        assert abs(sum(s[-1]for s in vals)-1)<1e-10
        marginal=[0.]*length;prob=Counter()
        for h,r,t,v,m in vals:
            assert h>=fix and (res-(h-fix),top,bot)==(r,t,v)
            used=wire.counts(h-fix,length)
            assert sum(used)==left and all(c<=share[i]for i,c in enumerate(used))
            assert m>0
            for j,a in enumerate(wire.counts(h,length)):marginal[j]+=m*int(a>0)
            prob[h]+=m
        if arm:
            assert len(prob)==len(vals) and abs(present(lead)-marginal[lead])<1e-9
        row['hands'+str(arm)]=len(prob);row['lead'+str(arm)]=marginal[lead]
        row['mae'+str(arm)]=st.fmean(abs(marginal[j]-present(j))for j in range(length))
        row['fam'+str(arm)]=marginal
    return row
def run():
    verify('RANK');summary=[];logs=[];checks=[];seen={}
    def one(q,n=5):
        k=stamp(q,n)
        if k not in seen:seen[k]=law(proc,q,n)
        return seen[k]
    def stamp(q,n):return hashlib.sha256(json.dumps([q,n],sort_keys=True).encode()).hexdigest()
    with subprocess.Popen([EXE],stdin=-1,stdout=-1)as proc:
        try:
            for i in range(96):
                m=get(W/f'paired/{i}.gz')['plan'];o=m['o']
                s=get(U/'measure/Plan'/(o['id']+'.gz'))
                cap=s['capture'][str(o['step'])]
                for c,world in enumerate(cap):
                    for a in o['ix']:
                        b=world[a].get('bound')
                        if not b:continue
                        try:q,_,_=p.decode(b)
                        except p.Outside:continue
                        qcopy,_,_=p.decode(dict(b,bag=b['bag'][::-1]))
                        assert qcopy==q
                        r=one(q)
                        logs.append(dict(n=i,c=c,ix=a,signature=stamp(q,5),empty=int(not q['bag']),**r))
                if i%20==0:guard()
            pool=[wire.Card(1,6),wire.Card(1,0,5),wire.Card(2,0,30),wire.Card(2,8,expose=2)]
            for pinned in (0,1):
                bag=wire.pack([0]*7+[1]*3+[2]+[3]*pinned)
                q=dict(pool=pool,hp=(24,0),bag=bag,active=bag,top=(3,)*pinned,bottom=())
                checks.append(dict(pin=pinned,**one(q)))
            # Independent exact comparison across known tops, bottoms and reshuffles.
            for a in itertools.product([0,1,3],[0,1],[0,1,2,3,4,5,6]):
                t,u,v=a
                bag=[0]*t+[1]*u+[2]*v
                q=dict(pool=pool,hp=(22,0),bag=wire.pack(bag),active=wire.pack(bag+[0,0,1,2,3,3]),top=(0,)*t,bottom=(1,)*u)
                for n in [1,4,5]:
                    vals=sample(proc,q,0,n);fix,middle,k,*rest=physical(q,n)
                    weights=Counter(wire.pack(fix+list(x))for x in itertools.combinations(middle,k))
                    alln=sum(weights.values())
                    assert len(vals)==len(weights) and all(abs(w/alln-next(p for z,b,s,d,p in vals if z==h))<1e-10 for h,w in weights.items())
                    one(q,n)
        finally:proc.stdin.close()
    assert proc.returncode==0
    for label,x in [('all',logs),('unique',list({r['signature']:r for r in logs}.values())),('empty',[r for r in logs if r['empty']])]:
        row=dict(arm=label,n=len(x),dup=sum(r['hands0']==1 and r['count']>2 for r in x),
           **{k:st.fmean(r[k]for r in x)for k in ('hands0','hands1','mae0','mae1')},
           before=st.fmean(abs(r['lead0']-r['true'])for r in x),after=max(abs(r['lead1']-r['true'])for r in x))
        summary.append(row);print(row)
    log(D/'DRAW.json',dict(native=summary,example=checks,stress=3*2*7*3))
    print(checks)
    log(W/'law.gz',logs)
if __name__=='__main__':run()
