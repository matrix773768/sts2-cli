"""Single-core process measurements. No initial actor caches between replicates."""
from matrix import *
import ctypes as ct
class Mem(ct.Structure):
    _fields_=[('cb',ct.c_ulong),('faults',ct.c_ulong)]+[(name,ct.c_size_t)for name in ('peak','rss','pp','p','pnp','np','page','peakpage','priv')]
def peak(z):
    m=Mem();m.cb=ct.sizeof(m)
    assert ct.windll.psapi.GetProcessMemoryInfo(ct.c_void_p(int(z._handle)),ct.byref(m),ct.sizeof(m))
    return m.peak
names='ref,A1,A2,clock,time,pool,base,wideC,demand,equal,plan0,plan,tail'
columns='hp rep mode first loss steps cold_ns play_ns wall_ns cpu_ns exact_nodes exact_edges decisions quotes bags marg joint dp frontiers trials pairs hits raw kept attempts closed tail_ns'.split()
def batch(c,mode,rep=10):
    i,a,hp=config(c)
    h=list(hp)[0];end=6 if c<24 else 7
    d=12 if c<24 else 22
    with subprocess.Popen([W/'front.exe','bench',str(i),str(a),str(h),str(d),str(end),str(rep),mode],text=True,stdout=-1)as job:
        parsed=[];pk=0
        for r in csv.reader(job.stdout):
            assert r[0]=='BENCH'and len(r)==len(columns)+1
            try:pk=max(pk,peak(job))
            except AssertionError:pass
            parsed.append(dict(cell=c,**dict(zip(columns,r[1:]))))
        assert job.wait()==0 and len(parsed)==rep*len(mode.split(','))
    for row in parsed:row['job_peak']=pk
    return parsed
def perf():
    raw=[]
    for c in range(1,30):
        assert shutil.disk_usage(W).free>72e9
        m=names if c<=15 else ('A1,A2,sim,K'+str(config(c)[1]+3) if c<=23 else 'A1,A2,clock')
        part=batch(c,m,10 if c<=23 else 6)
        save(W/f'p-{c}.csv',part)
        print(c,round(sum(int(r['wall_ns'])for r in part)*1e-6,2),max(x['job_peak']for x in part),flush=True)
        raw+=part
    save(W/'performance.csv',raw)
    analyse()
def analyse():
    raw=rows(W/'performance.csv');dest=[]
    for k,g in itertools.groupby(sorted(raw,key=lambda x:(int(x['cell']),x['mode'])),key=lambda r:(int(r['cell']),r['mode'])):
        rr=list(g)
        for x,y in zip(rr[::2],rr[1::2]):
            assert (x['first'],x['steps'],x['loss'])==(y['first'],y['steps'],y['loss'])
        cols=['cold_ns','play_ns','wall_ns','cpu_ns','exact_nodes','exact_edges','quotes','bags','marg','joint','dp','frontiers','trials','pairs','hits','raw','kept','attempts','closed','tail_ns']
        result=dict(cell=k[0],mode=k[1],n=len(rr),job_peak=max(int(x['job_peak'])for x in rr))
        for col in cols:
            v=[int(x[col])for x in rr];result[col]=statistics.median(v)
            if col in cols[:4]:result[col+'_max']=max(v);result[col+'_mean']=round(statistics.mean(v),2)
        dest.append(result)
    save(D/'COST.csv',dest)
if __name__=='__main__':perf()
