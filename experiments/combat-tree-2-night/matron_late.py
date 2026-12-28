"""Continue the same certified Long prefix, spend on T8+ while late choices are inexpensive."""
from matron_long import *
import matron_report as mr
import csv
def run(workers='3',check='0',dst='mat-late',eps='25',cap='120000'):
    cfg,_=from_long('Long')
    plan=get('mat-long/method.json')
    assert plan['cfg']==asdict(cfg) and plan['base']==pin(HOME/'matron_clip.py')
    keep(dst+'/method.json',dict(source=plan,method=pin(HOME/'matron_late.py'),cfg=asdict(cfg),
        through=7,eps_after=int(eps),cap_after=int(cap),reason='late quotes inexpensive from measured T8 and T9. No change to the policy.'))
    for j in range(1,8):
        old=f'mat-long/Long/a{j}.gz';new=f'{dst}/Long/a{j}.gz'
        if not(OUT/new).exists():save(new,get(old))
        assert get(new)==get(old)
    mc.expand=from_long
    mc.clip('Long',dst,workers,eps,cap,'no-previous','ml6',check)
def result(mode='table',dst='mat-late'):
    x=mr.check([('Long','mat-long'),('Long',dst)])
    a,b=x['SUM'][1:]
    assert a['lower']<=b['lower']<=b['upper']<=a['upper']
    for j in range(1,8):
        for f in (f'a{j}.gz',f'f{j}.json'):assert get('mat-long/Long/'+f)==get(dst+'/Long/'+f)
    if mode=='table':table('MATRON-TIGHT.csv',[a,b])
    if mode=='verify':
        data=list(csv.DictReader((DOC/'MATRON-TIGHT.csv').open(encoding='utf8')))
        assert data==[{k:str(v)for k,v in z.items()}for z in [a,b]]
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
