"""Close original blocks around the unfinished fight, with a separate prefix record."""
from common_p2 import *
from continue_p2 import OPEN
def main():
    cfg=verify_lock()
    safe()
    before=load(O/'pending.json')
    assert len(before['kept'])==887 and len(before['seeds'])==136
    for name,h in before['kept'].items():assert digest(O/'confirm'/name)==h
    new={r[0]:r for p in (O/'continued').glob('*.json') for r in load(p)['rows']}
    for i in range(832,1024,64):
        src=O/'blocks'/f'{i:04d}.json'
        if src.exists():continue
        assigned=cfg['seeds'][i:i+64]
        data=[]
        for s in assigned:
            if s==OPEN:continue
            f=O/'confirm'/f'{s}-P2.gz'
            if f.name in before['kept']:
                a=load(f)
                data.append([s,'P2',digest(f),f.stat().st_size,None,a['cpu'],a['od_ns']])
            else:
                if s not in new:return
                data.append(new[s])
        times=[(O/'confirm'/f'{s}-P2.gz').stat().st_mtime for s in assigned if s!=OPEN]
        put(src,dict(rows=data,start=min(times),end=max(times),resumed=True,open=[s for s in assigned if s==OPEN]))
        print('remaining block',i,len(data))
    if (O/'confirm.json').exists():return
    with mutex('producer'):
        rows=[r for p in sorted((O/'blocks').glob('*.json')) for r in load(p)['rows']]
        assert [r[0] for r in rows]==[s for s in cfg['seeds'] if s!=OPEN] and len(rows)==1023
        assert (O/'prefix.gz').exists()
        put(O/'confirm.json',dict(rows=rows,prefix=OPEN,prefix_sha=digest(O/'prefix.gz'),stop=time.time()))
if __name__=='__main__':main()
