"""Balance the second timing stratum. Exactly the same arms, order, hosts
and field.runone implementation as main_tree.run, grouping jobs per condition."""
from main_tree import *
import queue
def main():
    cfg=checkplan()
    tasks=queue.SimpleQueue()
    cases=roster()
    # No game outcomes enter the schedule. Interleave the seven replications.
    for j in range(1,8):
        for i in range(len(cases)):
            name=f"many/{cases[i]['rank']}-{j}.gz"
            if (OUT/name).exists():
                group(cases[i],j)
                continue
            tasks.put((i,j,name))
    def worker(k):
        with hosts() as host:
            for a in PANEL:runone(host,get('old.gz')[0],a,47215)
            while True:
                try:i,j,name=tasks.get_nowait()
                except queue.Empty:return
                r=cases[i];guard()
                shift=number('complete-outer',r['key'],j)
                start=(i+j)%len(PANEL)
                batch={a:runone(host,r,a,shift) for a in PANEL[start:]+PANEL[:start]}
                save(name,dict(key=r['key'],runs=batch))
                if i%5==0:print('many',i,j,'pending',tasks.qsize(),flush=True)
    with ThreadPoolExecutor(8) as ex:list(ex.map(worker,range(8)))
if __name__=='__main__':main()
