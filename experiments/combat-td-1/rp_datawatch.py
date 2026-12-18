from night import *
import rp_meter12
def run():
    rp_meter12.JOB=X
    last={};n=0
    with (X/(str(time.time_ns())+'.meter.jsonl')).open('xb') as f:
        while elapsed()<35580:
            tick=time.monotonic();last,v=measure(last)
            v.update(epoch=time.time(),at=now().isoformat(),free=free(),ac=power(),elapsed=elapsed())
            f.write(packed(v)+b'\n');f.flush();n+=1
            if not v['ac'] or v['free']<=STOP:
                if not (JOB/'stop.json').exists():put(JOB/'stop.json',v)
            if any((JOB/k).exists() for k in ('finish-watch.json','stop.json')):break
            while time.monotonic()-tick<120 and not (JOB/'finish-watch.json').exists():time.sleep(4)
    print(n,v)
if __name__=='__main__':run()
