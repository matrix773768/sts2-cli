"""Post hoc upper/lower evaluation of the high T4 budget as a whole-fight policy."""
import matron_clip as mc
from matron_four import define
from matron_eval import *
def from_long(a):
    assert a=='Long'
    grid,initial=define()
    return grid[a],dict(initial=initial,calls=[])
def main(workers='4',eps='250',cap='8400',check='0',dst='mat-long'):
    cfg,v=from_long('Long')
    keep(dst+'/method.json',dict(scope='after South, after common T4. Conditional rigorous bounds, not a new timing trial.',
        method=pin(HOME/'matron_long.py'),grid=pin(HOME/'matron_four.py'),base=pin(HOME/'matron_clip.py'),
        cfg=asdict(cfg),start=sha(root()),eps=int(eps),cap=int(cap)))
    mc.expand=from_long
    mc.clip('Long',dst,workers,eps,cap,'no-previous','ml6',check)
if __name__=='__main__':main(*sys.argv[1:])
