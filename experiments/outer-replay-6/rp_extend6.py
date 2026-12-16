"""Pre-outcome dose update after the timed census of 64 endpoints."""
from domain6 import *
from rp_batch6 import *
DOSE=DES/'after-speed.json'

def lock():
    if DOSE.exists():
        return read(DOSE)
    assert not (JOB/'models/frozen.json.gz').exists()
    speed=read(PHASE/'two.json.gz')
    d=dict(read(BUDGET),paired_extra=2,confirm=16,teacher_k=2,
        search='10 candidates max per arm, two generations, 4-key defense for challenger',
        empirical_seconds=speed['complete']-speed['dispatch'],baseline=pin(BUDGET),
        trial=pin(PHASE/'two.json.gz'),locked=now().isoformat(),
        reserve='Any indivisible last job crossing per-arm limit is charged and excluded',
        exploration='R conditional uniform without replacement on 256 sequences after rule. E/M 1+3x3, one low and one uniform M proposal per generation',
        search_cap=160,challenge_reserve='4 per enemy separate, no alternative if challenger ties',
        dual_check='largest absolute enemy interaction, smallest as control, 4 new keys each',
        transfer='first 4 held seeds in predeclared order, last card menu, choose once then reference',
        evaluation='primary Q minus V, held single 16 new keys. No tuning. Arm-specific ceiling plus common challenge and confirmation counts.')
    put5(DOSE,d)
    return d

def extend(workers):
    d=lock()
    with ProcessPoolExecutor(workers) as pool:
        run_tasks(pool,'repeat',[[s,q,'repeat',d['paired_extra']] for s,q,tag,n in train_tasks()])

if __name__=='__main__':
    lock() if sys.argv[1]=='lock' else extend(int(sys.argv[1]))
