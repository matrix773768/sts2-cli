"""Optional extension of variance and selection diagnostics, with no new decisions.
All unseen held queries were already locked. This allocation reads no held outcomes."""
from rp_batch8 import *

def extra():
    p=fast(TEST)
    lock=fast(LOCK)
    assert lock['blind']==pin(TEST)
    known=set(map(dbkey,p['units']['cal']))
    tasks=[dict(t,g='cal_ext',arms='H',tag='vital8/cal_ext/'+t['id']) for t in p['units']['confirm'] if dbkey(t) not in known]
    assert len(tasks)==130 and not (DATA/'cal_ext').exists()
    for t in tasks:
        b,=[v for v in lock['rows'] if v['t']['g']=='confirm' and dbkey(v['t'])==dbkey(t)]
        assert b['t']['moves']==t['moves'] and b['t']['seed']==t['seed']
    print(put5(DES/'extend.json.gz',dict(at=now().isoformat(),lock=pin(LOCK),tasks=tasks,
        distinction='Supplementary all-world calibration. Preserve initial 12-world results. No changes to N8 primary or models.',
        comparison='Validate all model picks under H; compare finite H8 selections under N8, never on the same keys.')))

if __name__=='__main__':extra()
