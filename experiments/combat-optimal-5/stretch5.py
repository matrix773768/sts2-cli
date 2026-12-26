"""Full-card proof retries after the single-effect and crossed experiments."""
from reach5 import *
def panel_waves(tag):
    bad={}
    if tag=='duo':
        for f in (J/'reach/duo').glob('*/ended.json'):
            if read(f)['statuses'][-1]=='equal':continue
            k=f.parent.name
            rows=sorted(read(p)['t']for p in f.parent.glob('*/result.json')if read(p)['status']in ['lower','interval'])
            if rows:bad[k]=rows[-1]
            else:bad[k]=read(J/f'grid/records/batch1/{k}.json')['t']
    else:
        cfg=read(J/f'panels/{tag}/plan.json')
        for q in cfg['rows']:
            v=read(J/f"panels/{tag}/results/{q['name']}.json")
            if v['best']and v['best'][1]!='equal':bad[v['key']]=v['best'][0]
    return bad
def register(tag,groups):
    bad=[]
    for group in groups:
        for k,t in panel_waves(group).items():
            bad.append((k,t,group))
    bad.sort(key=lambda x:(-int(x[2]=='duo'),-x[1],x[0]))
    store(f'stretch/{tag}.json',dict(rows=bad,at=now()))
    print(tag,len(bad),flush=True)
def run(tag,idx,n,duration):
    until=time.monotonic()+duration
    cfg=read(J/f'stretch/{tag}.json')
    for d in range(1,8):
        for k,base,group in cfg['rows'][idx::n]:
            dst=J/f'reach/{tag}/{k}/ended.json'
            if dst.exists():continue
            while ram()[1]<8_500_000_000 and time.monotonic()<until and left()>5600:time.sleep(20)
            if time.monotonic()>=until or left()<=5600:return
            safe(15e9);t=base+d
            f=read(J/f'grid/native/{k}.gz')['frame'];w=width5(Game(f),t,1)
            if w==0:a=dict(status='width')
            else:
                print(tag,k,t,w,now(),flush=True)
                a=layer(k,f,1,t,tag,280000000,'extra-'+group,'eco'+str(w),7050000)
            if a['status']not in ('lower','interval')or t>=24 or a['solve']['nodes']>=247000000:
                store(dst,dict(status=a['status'],t=t,at=now()))
if __name__=='__main__':
    tag=sys.argv[2]
    if sys.argv[1]=='plan':register(tag,sys.argv[3:])
    elif sys.argv[1]=='one':run(tag,*map(int,sys.argv[3:]))
    elif sys.argv[1]=='run':
        n=int(sys.argv[3])
        assert n in [1,2,3]
        ps=[subprocess.Popen([sys.executable,'-B',__file__,'one',tag,str(j),*sys.argv[3:]])for j in range(n)]
        codes=[p.wait()for p in ps]
        print(codes,now(),flush=True);assert not any(codes)
