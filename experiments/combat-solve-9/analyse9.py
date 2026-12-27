"""Rational enumeration of two successive, observable decisions on real DEV starts."""
from common9 import *
from fractions import Fraction as F
from collections import Counter
from statistics import mean
def decode(k,n):return list(k.to_bytes(n,'little'))
def forest(lines):
    v={};p={};a={};cost={};rows={};edge={}
    for t in lines:
        k,*rest=t.split()
        if k=='root':continue
        idx,*b=map(int,rest)
        if k=='N':
            path,n,paid,den,*children=b
            pairs=list(zip(children[::2],children[1::2],strict=True))
            assert idx==len(v)+1 and den>0 and all(j in v and w>0 for j,w in pairs)
            assert sum(w for j,w in pairs)<=den
            v[idx]=paid+sum((v[j]*w for j,w in pairs),F())/den
            p[idx]=decode(path,n)
            edge[idx]=(paid,den,pairs)
        elif k=='A':
            path,n,paid,den=b
            a[idx]=decode(path,n)
            cost[idx]=(paid,den)
            rows[idx]=[]
        else:
            assert k=='B'
            w,*menu=b
            assert w>0 and all(j in v for j in menu)
            rows[idx].append((w,menu))
    return v,p,a,cost,rows,edge

def inspect(lines):
    v,p,a,cost,rows,edge=forest(lines)
    width=max([len(menu)for group in rows.values()for _,menu in group]+[1])
    def bill(i,selector):
        paid,d=cost[i]
        assert sum(w for w,m in rows[i])<=d
        return paid+sum((w*v[selector(m)]for w,m in rows[i]),F())/d
    def nth(m,h):return m[h] if h<len(m)else m[0]
    def best(m):return min(m,key=lambda j:v[j])
    matrix={(i,h):bill(i,lambda m:nth(m,h))for i in a for h in range(width)}
    adapt=[bill(i,best)for i in a]
    base=matrix[0,0]
    one=min([matrix[i,0]for i in a]+[adapt[0]])
    two=min(adapt)
    # Fixed and inherited search share precisely the same finite menu.
    # One evaluation pays for one complete deterministic conditional rule.
    def search(inherit):
        chosen=(0,0);tried=[chosen]
        todo=list(matrix)
        while len(tried)<len(todo):
            left=[u for u in todo if u not in tried]
            def key(u):
                i,h=u
                if inherit:
                    k,l=chosen
                    return (int(i!=k)+int(h!=l),i+h,max(i,h),i)
                return (int(i>0)+int(h>0),i+h,max(i,h),i)
            take=min(left,key=key)
            tried.append(take)
            if matrix[take]<matrix[chosen]:chosen=take
        return tried
    hit=[]
    for (i,h),q in matrix.items():
        if i*h and max(q,0)<base and matrix[i,0]>=base and matrix[0,h]>=base:
            hit.append((base-q,i,'index',str(h),matrix[i,0],matrix[0,h],q))
    # Additional counterfactual. Use the same visible action word on
    # either branch, only if offered in that state's own menu.
    paths={tuple(path)for group in rows.values()for w,m in group for j in m[1:] for path in [p[j]]}
    for word in sorted(paths):
        def match(m):return next((j for j in m if tuple(p[j])==word),m[0])
        z=bill(0,match)
        if z<base:continue
        for i in list(a)[1:]:
            if matrix[i,0]<base:continue
            q=bill(i,match)
            if q<base:
                hit.append((base-q,i,'word','.'.join(map(str,word)),matrix[i,0],z,q))
    fixed,rolling=search(False),search(True)
    out=[]
    for n in sorted(set([1,2,4,6,8,12,16,24,len(matrix)])):
        if n>len(matrix):continue
        def score(order):return min(matrix[k]for k in order[:n])
        out.append(dict(evaluations=n,fixed=str(score(fixed)),inherited=str(score(rolling))))
    return (dict(base=str(base),one=str(one),two=str(two),A=len(a),B=width,policies=len(matrix),
        best_common=str(min(matrix.values())),first_only=str(min(matrix[i,0]for i in a)),second_only=str(adapt[0]),
        winner=adapt.index(min(adapt)),interactions=len(hit)),out,
        [dict(saved=str(gain),first=i,path='.'.join(map(str,a[i])),rule=kind,second=q,base=str(base),
          only_A=str(x),only_B=str(y),both=str(z),strict=int(x>base and y>base))
         for gain,i,kind,q,x,y,z in sorted(hit,reverse=True)])
def analyse(*folders):
    pool=eligible()
    data=[];curves=[];witnesses=[]
    for f in folders:
        for j in load(f+'/lock.json')['ids']:
            path=OUT/f/f'{j}.gz'
            k=load(path)['lines'];meta=list(map(int,k[0].split()[1:]))
            row=dict(batch=f,j=j,rank=pool[j]['rank'],room=pool[j]['room'],hash=hashfile(path),ns=meta[-1])
            if k[0].startswith('fail'):
                data.append(dict(**row,status='open',calls=meta[0],atoms=meta[1]));continue
            info,curve,found=inspect(k)
            data.append(dict(**row,status='exact',calls=meta[1],atoms=meta[2],**info))
            for p in curve:curves.append(dict(batch=f,j=j,**p))
            for p in found:witnesses.append(dict(batch=f,j=j,rank=row['rank'],**p))
            print(f,j,row['rank'],*[round(float(F(info[x])),5)for x in ('base','one','two')],len(found))
    print('total',len(data),len(curves),len(witnesses))
    print('strict',[(r['j'],r['rule'],r['second'],round(float(F(r['saved'])),4))for r in witnesses if r['strict']][:9])
    table('SMALL.csv',data);table('ORDER.csv',curves)
    if witnesses:table('JOINT.csv',witnesses)
if __name__=='__main__':analyse(*sys.argv[1:])
