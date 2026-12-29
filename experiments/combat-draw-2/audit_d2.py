"""Check committed trees by an independent reverse pass in Python, never calling update()."""
from points_d2 import *
from quality_d2 import argmin
import copy
def close_enough(a,b):assert abs(a-b)<max(1.e-6,1.e-10*abs(a)),(a,b)
def prove(z,flags,H):
    tree=z['tree'];assert tree
    wins={};vals={};bounds={};counts=Counter()
    for i in reversed(range(len(tree))):
        d,j,prob,_,acts=tree[i]
        cur=[];los=[];his=[]
        for a in acts:
            paid,base,price,low,high,term,kids=a
            v=base;lo=paid*1000;hi=lo if term else math.inf
            if kids:
                counts['laws']+=1;counts['atoms']+=len(kids)
                close_enough(sum(t[0]for t in kids),1.)
                v=lo;hi=lo
            for p,m,via,init,child,sid,source,turn in kids:
                assert -1e-14<=m<=p+1e-10 and p>=0
                if child==-1:
                    u=init;ll=0;hh=0 if source==sid else math.inf
                else:
                    assert child>i and tree[child][0]==d+1
                    close_enough(tree[child][2],prob*(m if flags&2 else p))
                    u=vals[child];ll,hh=bounds[child]
                f=u
                if flags&1:
                    f=init
                    if flags&1024:f=(u+init)/2
                    if flags&2048:f=min(max(u,init-3000),init+3000)
                v+=m*(via+u)+(p-m)*(via+f)
                if p>m and flags&4:
                    hi=math.inf;lo+=m*(via+ll);counts['gaps']+=1
                else:hi+=p*(via+hh);lo+=p*(via+ll)
            close_enough(v,price);close_enough(lo,low)
            if high is None:assert math.isinf(hi)
            else:close_enough(hi,high)
            cur.append(v);los.append(lo);his.append(hi)
        best=0
        for k,u in enumerate(cur):
            if u<cur[best]-1e-8:best=k
        if i:assert best==j or abs(cur[j]-cur[best])<1e-6
        else:
            assert best==z['pre'] and j==z['post']
            for q,t in zip(cur,z['menu'],strict=True):close_enough(q,t[2])
        wins[i]=best;vals[i]=cur[best];bounds[i]=(min(los),min(his))
    counts['nodes']=len(tree)
    if H:
        gaps={};weights={}
        for path,events,rem,ws in z['law']:
            holes=[(0.,1.,0)];numbers=[]
            for j,(a,b,r,l,p,seq)in enumerate(events):
                assert a<=r<=b and l-1e-10<=r<=l+p+1e-10
                close_enough(math.prod((y-x)/n for x,y,n in seq),p)
                k=next(k for k,t in enumerate(holes)if t[:2]==(a,b))
                holes.pop(k);left=max(a,min(l,b));right=max(left,min(l+p,b))
                if left>a+1e-13:holes.append((a,left,j))
                if b>right+1e-13:holes.append((right,b,j))
                numbers.append(right-left)
            close_enough(sum(h-l for l,h,_ in holes),rem)
            for a,b,k in holes:numbers[k]+=b-a
            assert len(ws)==sum(v>0 for v in numbers)
            for value,reported in zip((i for i in numbers if i>0),ws):close_enough(value,reported)
            gaps[path]=holes;weights[path]=ws[:]
        for path,k,owner,a,b,r,l,p,x,y,left,right in z['cuts']:
            assert a<r<b and l-1e-10<=r<=l+p+1e-10 and p>0
            holes=gaps[path];w=weights[path];assert k==len(w)
            holes.remove((a,b,owner))
            close_enough(x,min(max(l,a),b));close_enough(y,min(max(l+p,x),b))
            close_enough(2*left,a+x);close_enough(2*right,b+y)
            w[owner]-=right-left;w.append(right-left)
            for t in [(a,left,owner),(left,x,k),(y,right,k),(right,b,owner)]:
                if t[1]>t[0]:holes.append(t)
            close_enough(sum(w),1.);assert min(w)>=-1e-10
            counts['cuts']+=1
        for j,m in enumerate(z['menu']):
            if not m[6]or j not in weights:continue
            w=weights[j]
            if len(w)!=m[-1]:assert z['counter'][2]and len(w)==m[-1]+1;continue
            for t,p in zip(tree[0][-1][j][-1],w,strict=True):close_enough(t[0],p)
    return counts
def audit(tag,flags):
    guard(True);verify_sources()
    cold=hp.verify12
    stats=Counter();negative={};files={};h=None
    for number,rkey in enumerate(['p2Normal-0-open','p1Boss-1-mid','p2Elite-2-open','p1Elite-1-mid','p1Boss-2-mid']):
        r,q,s=next(t for t in roots('pilot')if t[0]['key']==rkey)
        H=r['arm']=='H'
        f=OUT/'runtime'/f'{time.time_ns()}.jsonl'
        mode=flags if H else 8
        with setting(D2=mode,D2_K=4,D2_TRACE=1,D2_OUT=str(f)),closing(Client(tag))as host:
            a=once_at(host,r,q,s,inspect=True,trace=True)
            z=orjson.loads(f.read_bytes())
            result=prove(z,mode,H);stats.update(result)
            if H:
                w=a['s'];stats['diff']+=w['work']['checks']
                assert w['work']['checks']>0
                stats['net']+=z['share'][0][16]
                stats['prefix']+=z['share'][0][14]
                if h is None:h=z
            files[rkey]=save('self/'+tag+str(flags)+'/'+rkey+'.gz',orjson.dumps(dict(trace=z,answer=a,flags=mode)))
        if H:
            with setting(D2=mode,D2_K=4,D2_TRACE=0,D2_OUT=''),closing(Client(tag))as host:
                for salt in [1499,4049]:
                    answer=once_at(host,r,q,s,audit_salt=salt)['s']
                    assert all(answer[k]==w[k]for k in ('menu','j','columns','steps','nodes','fuel','risk','atoms'))
                    stats['salt']+=1
        info(rkey,result)
    def altered(k):
        z=copy.deepcopy(h)
        b=next(a for n in z['tree']for a in n[4] if a[-1])
        if k=='weight':b[-1][0][0]+=.01
        elif k=='physical':b[-1][0][1]=1.01
        elif k=='sum':b[2]+=2
        elif k=='lower':b[3]+=2
        elif k=='gap':z['cuts'][0][-1]+=.01
        elif k=='pre':z['pre']=len(z['menu'])+1
        prove(z,flags,True)
    for k in ['weight','physical','sum','lower','pre']+(['gap']if stats['cuts']else[]):
        negative[k]=cold.reject(lambda:altered(k))
    info(stats,negative,save(f'self/{tag}{flags}.json',dict(stats=stats,negative=negative,files=files)))
if __name__=='__main__':audit(sys.argv[1],int(sys.argv[2]))
