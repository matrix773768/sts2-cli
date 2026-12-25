from cycles import *
import pickle,gzip
def at(act,V):
    p,c,edges,n=act
    return c+sum((w*V[k]for k,w in edges),F(0))/n
def simultaneous(group,A,V):
    # Solve (I-P)x=c on this transient component with exact pivoting.
    j={k:x for x,k in enumerate(group)};n=len(group);mat=[]
    for i,k in enumerate(group):
        act,c,edges,den=A[k];row=[F(0)]*(n+1);row[i]=F(den);row[n]=c*den
        for y,w in edges:
            if y in j:row[j[y]]-=w
            else:row[n]+=w*V[y]
        mat.append(row)
    for i,row in enumerate(mat):
        assert row[i]>0
        a=row[i]
        for l in range(i,n+1):row[l]/=a
        for r in mat[i+1:]:
            if not r[i]:continue
            b=r[i]
            for l in range(i,n+1):r[l]-=row[l]*b
    for i in reversed(range(n)):
        V[group[i]]=mat[i][n]-sum(mat[i][k]*V[group[k]]for k in range(i+1,n)if mat[i][k])
def solve(data):
    groups=parts(data);V={k:v for k,(v,_,_)in data.items()if v is not None}
    A={};multi=[]
    for group in groups:
        if len(group)==1:
            k=group[0];A[k]=min(data[k][2],key=lambda a:at(a,V));V[k]=at(A[k],V);continue
        for k in group:
            v,p,opts=data[k];A[k]=next((a for a in opts if a[0]==p),opts[0])
        steps=0
        while True:
            simultaneous(group,A,V);steps+=1;changed=False
            for k in group:
                a=min(data[k][2],key=lambda x:at(x,V))
                if at(a,V)<V[k]:changed=True;A[k]=a
            if not changed:break
        multi.append([len(group),steps])
    for k,p in A.items():
        assert at(p,V)==V[k]==min(at(x,V)for x in data[k][2])
    print('solved',len(V),len(A),len(multi),max(multi,default=0),max(y.denominator.bit_length()for y in V.values()),flush=True)
    return V,A,multi
def load_data(t=10):
    with gzip.open(K/f'pilot/scc-{t}.gz','rb')as f:return pickle.load(f)
def save_solution():
    start=tick()
    data=load_data();V,A,multi=solve(data)
    print([(float(V[k]),str(V[k])[:110])for k in roots3(4,22)],flush=True)
    # Lower certificate only needs the corrected pre-deal states.
    val=[[g,b,str(V[k])]for k in A for g,b,h,e,d in [k] if h is None]
    put(OUT/'potential.gz',dict(t=10,values=val,multi=multi,**elapsed(start)))
    put(OUT/'strategy.gz',[[g,b,h,e,d,list(A[k][0]if k in A else data[k][1]),str(v)]for k,v in V.items()for g,b,h,e,d in [k]])
    print('saved',len(val),now(),flush=True)
if __name__=='__main__':save_solution()
