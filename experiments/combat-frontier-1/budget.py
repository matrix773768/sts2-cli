"""Post-lock cost diagnostics only; match by timings without opening more outcome data."""
from performance import *
def more():
    cfg=dict(purpose='Equal-cost ordinary widening. k4 already saturated, spend surplus on a real longer forecast. Choose nearest matched mean of per-cell median policy times only, never by loss. Keep original M results.',menu='demand@6 against equal@6,8,10,12 and A2@6 cold repeat',repeat=12)
    if not (D/'LOCK-Cost.json').exists():stamp('Cost',cfg,[])
    out=[]
    for c in range(7,16):
        i,a,hps=config(c)
        for j in range(2):
            for b in ([6,8,10,12]if not j else [12,10,8,6]):
                r=call(c,'bench',12,b,6,'demand,equal,ref,A2' if b==6 else 'equal')
                for k in csv.reader(r.splitlines()):
                    out.append(dict(cell=c,budget=b,batch=j,**dict(zip(columns,k[1:]))))
        print(c,flush=True)
    save(W/'costcheck.csv',out)
    choose()
def choose():
    data=rows(W/'costcheck.csv')
    av={};report=[]
    for b in [6,8,10,12]:
        for m in (['demand','equal','ref','A2'] if b==6 else ['equal']):
            for c in range(7,16):
                group=[x for x in data if int(x['cell'])==c and int(x['budget'])==b and x['mode']==m]
                med=lambda f:round(statistics.median(int(x[f])for x in group)/1e6,6)
                report.append(dict(cell=c,budget=b,mode=m,n=len(group),median=med('play_ns'),cold=med('cold_ns'),slow=max(int(x['play_ns'])for x in group)/1e6))
            av[b,m]=statistics.mean(r['median']for r in report[-9:])
    save(D/'COLD.csv',report)
    b=min([6,8,10,12],key=lambda x:abs(av[x,'equal']/av[6,'demand']-1))
    print(av,b,flush=True)
    if b!=6:
        for c in range(7,16):sweep(c,b,'equal','Matched')
        collect('Matched',range(7,16),[b],[12,16])
if __name__=='__main__':more()
