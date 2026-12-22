"""Second implementation: independent scalar specification, stack replay, and packet verification."""
from exam_spec import *
from functools import lru_cache
from operator import add,mul,sub,le,ge
def spec(q,w):
    i,j,k,r,g,d,f=q
    s,budget,goal,flag,cards=w
    def leaf(a):
        u=a[:12];n,p,v,l=a[12:16]
        return [u[0]*n,p*u[1],n*u[2]+s*n,n*u[3]+v*p,p*n*u[4],max(n*u[5]-l,0),p*u[6]+p*v,
            u[7]+p*s,u[8]+v*n,n*max(u[9]-l,0),u[10]+p*l,s+u[11]*n,n*u[8]+n*s*p,
            v+max(n*u[1]-l,0),s+p*u[3]+p*l,n*v+p*u[11],n*u[4]+n*v*p,n*max(u[6]-l+s,0),
            u[10]*n+p*v,s+n*u[0]+n*v,s*p+max(u[2]*n-l,0),v*n*p+u[7],0]
    projections=[leaf(row) for row in cards]
    feasible=[]
    for mask in range(1,2**len(cards)):
        if not d and mask&(mask-1):continue
        selected=[h for h in range(len(cards))if (mask>>h)&1]
        if g in (1,3) and sum(cards[h][16]for h in selected)>budget:continue
        if g>=2 and sum(projections[h][k]for h in selected)<goal:continue
        a=sum(projections[h][i]for h in selected)
        b=sum(projections[h][j]for h in selected)
        if r==1:a+=b
        if r==2:a-=b
        if r==3:a=sum(max(projections[h][i]-projections[h][j],0) for h in selected)
        if r==5 and not flag:a=b
        feasible.append([a,b])
    if not feasible:return EMPTY
    def read(vals):
        u=sorted(vals)
        if f==0:return u[-1]
        if f==1:return u[0]
        if f==2:return sum(u)
        return u[-1]-u[0]
    am,bm=zip(*feasible)
    return read(am)-(read(bm) if r==4 else 0)
def source(z):
    main=[];carry=[]
    for key in sorted(z['panel']):
        for j,(q,w,y) in enumerate(z['panel'][key]):
            assert y==spec(q,w)
            main.append((key,j,q,w,y))
            if j<4 and key.startswith(('early','familiar')):carry.append(('old-'+key,j,q,w,y))
    for k in sorted(z['pairs']):
        for idx,(four,marks)in enumerate(z['pairs'][k]):
            for j,(q,w,y) in enumerate(four):
                assert y==spec(q,w)
                main.append(('four|'+k,4*idx+j,q,w,y))
                if j%2:
                    other,v,z0=four[j-1]
                    assert q==other and w[:3]==v[:3] and (y==z0)==(j==3)
                    diffs=[(i,b)for i,(a,d)in enumerate(zip(w[4],v[4]))for b,(x,o)in enumerate(zip(a,d))if x!=o]
                    if w[3]!=v[3]:diffs.append((-1,3))
                    assert diffs==[tuple(marks[j//2])]
    new={}
    for i,group in z['adapt'].items():
        a=[]
        for mode,u in group.items():
            for j,(q,w,y) in enumerate(u):
                assert y==spec(q,w)
                if mode!='support':a.append((mode,j,q,w,y))
        new[i]=a+carry
    return main,new
@lru_cache(None)
def positions(n):return [[j for j in range(n)if (1<<j)&k]for k in range(1,1<<n)]
OPER={'+':add,'*':mul,'-':sub,'le':le,'ge':ge}
class Bad(Exception):pass
def replay(seq,w):
    args=dict(zip(('strength','energy','target'),w[:3]))
    stack=[];n=len(w[-1])
    cost=reads=units=fields=peek=step=0
    def scalar(x):
        if abs(x)>=1073741824:raise Bad(7)
        return int(x)
    def apply(op,a,b):
        if isinstance(a,list)or isinstance(b,list):
            if a is None or b is None:raise Bad(4)
            if not isinstance(b,list):b=[b]*len(a)
            if not isinstance(a,list):a=[a]*len(b)
            if len(a)!=len(b):raise Bad(4)
            return [scalar(op(x,y))for x,y in zip(a,b)]
        if a is None or b is None:return None
        return scalar(op(a,b))
    def done(value,status):
        return (value,status,step,reads,units,cost,fields,peek)
    try:
        for step,j in enumerate(seq,1):
            if step>64:raise Bad(2)
            if j<0 or j>=len(OP):raise Bad(3)
            tok=OP[j];cost+=1
            if cost>48000:raise Bad(5)
            if tok=='STOP':
                if len(stack)!=1 or type(stack[0])==list:raise Bad(4)
                return done(EMPTY if stack[0]is None else stack[0],0)
            if tok in args:stack.append(args[tok])
            elif tok in FIELDS or tok=='LOOK':
                k=n if tok!='LOOK' else 1
                cost+=k;units+=k;reads+=1
                if reads>20 or cost>48000:raise Bad(5)
                if tok=='LOOK':
                    if step>1:raise Bad(6)
                    peek=1
                else:
                    h=FIELDS.index(tok);fields=fields|(1<<h)
                    stack.append([r[h]for r in w[-1]])
            elif tok=='TURN':stack.append(stack.pop(-2))
            elif tok=='COPY':stack.append(stack[-1])
            elif tok in OPER:
                b=stack.pop();a=stack.pop()
                v=apply(OPER[tok],a,b)
                if type(v)==list:cost+=len(v)
                stack.append(v)
            else:
                v=stack.pop()
                if type(v)!=list:raise Bad(4)
                if tok=='KEEP':
                    a=stack.pop()
                    if len(a)!=len(v) or not set(v)<={0,1}:raise Bad(4)
                    cost+=len(a);result=[a[j] for j,mark in enumerate(v) if mark]
                elif tok=='SET':
                    if len(v)!=n:raise Bad(4)
                    masks=positions(n);cost+=sum(map(len,masks))
                    result=[scalar(sum(v[b]for b in mask))for mask in masks]
                elif tok=='Z':
                    cost+=len(v);result=[a if a>0 else 0 for a in v]
                else:
                    cost+=len(v)
                    result=scalar({'MIN':min,'MAX':max,'SUM':sum}[tok](v)) if v else None
                stack.append(result)
            if cost>48000:raise Bad(5)
            if len(stack)>12:raise Bad(8)
        raise Bad(2)
    except Bad as x:return done(ERROR,x.args[0])
    except (IndexError,TypeError):return done(ERROR,4)

def verify(live):
    h,cfg=run_id(live);check()
    if live:
        assert fh(D/'vault/data.gz')==js('plan.json')['vault']['data']
        z=unpack(D/'vault/data.gz')
    else:z=visible('development')
    main,new=source(z)
    signed=js(h/'sent.json')
    for k,a in [('questions',main)]+[('challenge'+j,new[j])for j in cfg['words']]:
        f=h/(k+'.gz');assert fh(f)==signed[k]
        assert unpack(f)==[[q,w[3]]for _,_,q,w,y in a]
    for j in cfg['words']:
        f=h/('train'+j+'.gz');assert fh(f)==signed['train'+j]
        demos=unpack(f);u=z['adapt'][j]['support']
        assert len(demos)==len(u)
        if live:
            values=h/('labels'+j+'.gz')
            assert signed['labels'+j]==fh(values) and unpack(values)==[y for q,w,y in u]
        for (p,bit,code),(q,w,y) in zip(demos,u):
            assert q==p and bit==w[3] and replay(code,w)[:2]==(y,0)
    paths=js(h/'predictions.json')['files'];scores=js(h/'scores.json')['files']
    metrics=[];count=0
    for arm,s,step in loops(cfg):
        for k in tests(cfg,step):
            a=main if k=='general' else new[k[1:].split('-')[0]]
            p=code_path(h,arm,s,step,k)
            dst=h/'scored'/p.relative_to(h/'output').with_suffix('.npz')
            assert paths[p.relative_to(h).as_posix()]==fh(p)
            assert scores[dst.relative_to(h).as_posix()]==fh(dst)
            out=get_np(dst)
            code=unpack(p)['code']
            assert len(code)==len(a)
            seen={};cases=[];summary=defaultdict(list)
            for (group,i,q,w,y),v in zip(a,code):
                r=replay(v,w)
                cases.append(r)
                bit=w[3] if v[:1]==[LOOK] else 2
                signature=(tuple(q),bit)
                if signature in seen:assert v==seen[signature]
                seen[signature]=v
                summary[group].append(int(r[:2]==(y,0)))
            # Non-anticipation across identical questions: LOOK decision cannot depend on signal.
            assert not any(bit!=2 and (q,2)in seen for q,bit in seen)
            assert np.array_equal(out['m'],np.array(cases,np.int64))
            assert np.array_equal(out['truth'],[a0[-1] for a0 in a])
            assert np.array_equal(out['hit'],[r[:2]==(w[-1],0) for r,w in zip(cases,a)])
            metrics.extend([arm,s,step,k,g,sum(v),len(v)]for g,v in summary.items())
            count+=len(cases)
        if live:
            state('independent validation',arm,f'validated {s}/{step}',None)
            assert left()>900
    assert len(paths)==len(scores)and count==js(h/'scores.json')['rows']
    put(h/'audit-counts.gz',metrics)
    put(h/'validation.json',dict(rows=count,files=len(scores),stats=len(metrics),signature=fh(h/'audit-counts.gz')))
    print('verified',count,len(metrics))
if __name__=='__main__':
    assert sys.argv[1]in ('live','dress')
    with job('audit-'+sys.argv[1]):verify(sys.argv[1]=='live')
