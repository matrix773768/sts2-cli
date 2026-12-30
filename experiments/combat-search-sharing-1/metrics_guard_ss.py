"""Budget and guard receipts under this study's namespace only."""
from envss import *
def safety():
    jobs=[read(p)for p in sorted((OUT.parent/'jobs').glob('*.json'))]
    assert all(not a['active']and a['peak']<=a['limit']and a['limit']<=6000000000 for a in jobs)
    times=sorted((a['at'],a['at']+a['elapsed'])for a in jobs)
    assert all(a[1]<=b[0]+.01 for a,b in zip(times,times[1:]))
    return dict(job_count=len(jobs),failed=[a['args']for a in jobs if a['result']],
        wall_job=round(sum(a['elapsed']for a in jobs),2),peak=max(a['peak']for a in jobs),
        disk_floor=min(a['free']for a in jobs),ram_floor=min(a['ram']for a in jobs),
        elapsed=round(36000-remaining(),3),at=now(),end=END)
if __name__=='__main__':info(safety())
