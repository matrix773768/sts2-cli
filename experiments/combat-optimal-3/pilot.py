from rules3 import *
def engine(a,t):return 'k'+str(width(a,t))
def trial(tag,i,a,ts,mode=1):
    f=K/f'pilot/{tag}/{cell(i,a)}-{mode}.json'
    if f.exists():return
    work=[];z=None;last=None
    for t in ts:
        if last!=engine(a,t):
            if z:z.close()
            last=engine(a,t);z=DP(last)
        row=layer(z,i,a,t,mode);work.append(row)
        v=sum(F(y[0])for y in row['v'].values())/len(roots(i))
        print(cell(i,a),mode,t,round(float(v),6),ok(row),round(row['ns']/1e6,1),row['stats'][9],row['stats'][7],int(row['peak']/1e6),now(),flush=True)
        if ok(row):break
    z.close();put(f,work)
if __name__=='__main__':
    tag=sys.argv[1]
    if tag=='first':
        for a in (0,1,7,10,4,19):trial(tag,0,a,range(6,10))
    else:
        for s in sys.argv[2:]:
            i,a,mode,*ts=map(int,s.split(','));trial(tag,i,a,ts,mode)
