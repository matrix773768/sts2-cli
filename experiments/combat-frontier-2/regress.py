"""The old 9 cells are strictly historical regression at their own six-turn setting."""
from trial import *
def go():
    ready()
    table=rows(DOC/'RESULTS-M.csv')
    detail=rows(AW/'M-roots.csv')
    out=[]
    for j in range(7,16):
        i=2+(j-7)//3;a=[0,28,7][(j-7)%3]
        selection=[x for x in detail if x['cell']==str(j) and x['mode']=='A1']
        hp=','.join(x['hp']for x in selection)
        assert hp==health(i,0)
        for h,methods in ((6,'A1,A2,clock,plan0'),(7,'A1,A2,clock,plan0'),(12,'F21')):
            raw=execute('dev2','flow',i,a,40,h,0,methods,namepath('regression'+str(h),'flow',i,a),hp)
            for arm in methods.split(','):
                z=[r for r in csv.reader(raw.splitlines())if r[0]=='FLOW'and r[1]==arm]
                assert [x[2]for x in z]==hp.split(',')
                def avg(k):return sum(float(r[k])*float(F(s['weight']))for r,s in zip(z,selection,strict=True))
                [prev]=[r for r in table if int(r['cell'])==j and r['mode']==(arm if h==6 else 'A1')]
                opt=float(prev['ref'])
                diff=avg(3)-float(prev['loss'])if h==6 else None
                assert diff==None or abs(diff)<1e-8
                out.append(dict(cell=j,i=i,a=a,method=arm+'@'+str(h),J=avg(3),V=opt,R=avg(3)-opt,unresolved=avg(4),change=diff))
    save(D/'REGRESSION.csv',out)
    for x in dict.fromkeys(z['method']for z in out):
        v=[r for r in out if r['method']==x]
        print(x,statistics.mean(r['R']for r in v),max(r['R']for r in v),max(r['unresolved']for r in v))
if __name__=='__main__':go()
