"""Measure the old code on developer cases before introducing a new forecast."""
from lab import *
from concurrent.futures import ThreadPoolExecutor
dev=[(0,1),(0,3),(0,4),(0,10),(0,15),(0,19),(0,22),(6,1),(6,3),(6,4),(6,10),(6,15),(6,19),(6,22)]
def run(j):
    i,a=j
    exe=AW/'front.exe'
    ready()
    b=7
    hs=health(i,a)
    n=16 if i==0 else 26
    def call(op,z,args,ms):
        base=W/f'old-{op}-{i}-{a}'
        if base.exists():return base.read_text('utf8')
        cmd=[exe,op,str(i),str(a),z,str(n),str(b),str(args),ms]
        t=time.perf_counter()
        ret=subprocess.run(cmd,text=True,capture_output=True)
        if ret.returncode:
            print('failed',cmd,ret.stderr,flush=True)
            (W/(base.name+'-error')).write_text(ret.stdout+ret.stderr)
            return ''
        base.write_text(ret.stdout,'utf8')
        return ret.stdout
    modes='A1,A2,clock'
    raw=call('bench',hs.split(',')[0],4,modes)
    ts=[r for r in csv.reader(raw.splitlines())if r[0]=='BENCH']
    print('bench',j,[(m,round(statistics.mean(int(r[8])*1e-6 for r in ts if r[3]==m),3))for m in modes.split(',')],flush=True)
    if a in (19,22) and i==6:return
    raw=call('eval',hs,1,modes)
    t=[r for r in csv.reader(raw.splitlines())if r[0]=='VALUE']
    if t:
        print('closed',j,[(m,round(statistics.mean(float(r[6])for r in t if r[4]==m)-float(ref(i,a)),5))for m in modes.split(',')],max(float(r[9])for r in t),flush=True)
if __name__=='__main__':
    ready()
    lock('DEV',dict(dev=dev,old='untouched first executable, 7 future, 16 / 26 reference. 6-19 6-22 initially speed only due to two-draw branching. Development only. Test detailed supply renewal against marginal forms. No tuning on other enemies.'),[AW/'front.exe',OLD/'front.rs'])
    with ThreadPoolExecutor(3)as p:list(p.map(run,dev))
