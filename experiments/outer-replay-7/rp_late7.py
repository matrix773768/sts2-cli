"""A disjoint ACT III-only panel to measure late-act coverage. Every new assignment stays in the ledger."""
from rp_origins7 import *
EXTRA=JOB/'design/late.json'

def lock():
    split=read(PLAN)
    d=read(open_pin(split['prior']))
    seen=d['prior']+sum(d['domains'].values(),[])+split['canon']
    new=[identity(2100000000+int(sig(['late',HEAD,k]),16)%9900000) for k in range(144)]
    for col in ['seed','master','canon','low32']:
        assert len({x[col] for x in seen+new})==len(seen+new)
    print(put5(EXTRA,dict(at=now().isoformat(),split=pin(PLAN),canon=new,
        role='late',use='All with qualified Act III menus. Separate from main confirmation. No replacements.')))

if __name__=='__main__':
    gate(800000000)
    if not EXTRA.exists():
        lock()
    jobs=[('late',v['seed']) for v in read(EXTRA)['canon']]
    with ProcessPoolExecutor(int(sys.argv[1])) as ex:
        for i,x in enumerate(ex.map(once_seed,jobs),1):
            if i%12==0:
                print('complete',i,flush=True)
