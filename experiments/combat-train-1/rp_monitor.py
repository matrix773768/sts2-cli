from session import *
def main():
    last={};n=0
    with (R/f'meter-{time.time_ns()}.jsonl').open('xb') as f:
        while remain()>300:
            last,v=rp_meter12.measure(last)
            v.update(stamp(),ac=power(),active=[p.name for p in (J/'tasks').iterdir() if not list(p.glob('jobs/*.json'))])
            f.write(packed(v)+b'\n');f.flush();n+=1
            if (not v['ac'] or v['free']<=105000000000) and not (J/'stop.json').exists():put(J/'stop.json',v)
            if any((J/k).exists() for k in ('finish-watch.json','stop.json')):break
            for _ in range(15):
                if (J/'finish-watch.json').exists():break
                time.sleep(2)
    print(n,v)
if __name__=='__main__':main()
