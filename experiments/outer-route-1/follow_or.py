"""Read closed production blocks in a separate bounded job. No outcome feedback to the workers."""
from audit_or import *
import watch_or
def follow():
    with lock('readback'),Observe() as observer:
        model=load_v()
        prev=time.time()
        while remaining()>1050:
            for path in sorted((U/'blocks/confirm').glob('*.json')):
                out=U/'audit-confirm'/(path.stem+'.gz')
                if out.exists():continue
                t=time.time()
                v=block(path,observer,model,'confirm')
                save(out,v)
                print(path.name,'FULL + independent readback',len(v['results']),round(time.time()-t,1),flush=True)
                prev=time.time()
            if (U/'confirm.json').exists() and len(list((U/'audit-confirm').glob('*.gz')))==len(load(U/'confirm.json')['stamps']):return
            if time.time()-prev>420 or (U/'stop').exists():return
            time.sleep(7)
if __name__=='__main__':
    if sys.argv[1:2]==['child']:
        assert sys.stdin.readline().strip()=='begin'
        follow()
    else:
        watch_or.__file__=__file__
        sys.exit(watch_or.supervise(['readback']))
