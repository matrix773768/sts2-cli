from night import *
def watch():
    path=JOB/'meters';path.mkdir(exist_ok=True)
    last={};n=0
    with (path/(str(time.time_ns())+'.jsonl')).open('xb') as f:
        while elapsed()<35580:
            tick=time.monotonic()
            last,v=measure(last)
            v.update(epoch=time.time(),at=now().isoformat(),free=free(),ac=power(),elapsed=elapsed(),
                     active=[p.name for p in (JOB/'tasks').iterdir() if not list(p.glob('jobs/*.json'))])
            f.write(packed(v)+b'\n');f.flush();n+=1
            if not v['ac'] or v['free']<=STOP:
                if not (JOB/'stop.json').exists():put(JOB/'stop.json',v)
            if any((JOB/k).exists() for k in ('finish-watch.json','stop.json')):break
            while time.monotonic()-tick<45 and not (JOB/'finish-watch.json').exists():time.sleep(2)
    print(n,v)
if __name__=='__main__':watch()
