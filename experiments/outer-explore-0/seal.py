"""Pin the complete new store, including failed jobs, with no changes to any parent."""
from outer import *
import rp_seal12
DOC_E=REPO/'docs/outer-explore-0-results.md'
def source():
    code=[p for p in CE.iterdir() if p.is_file()]
    def source_hash(p):
        if p==DOC_E or p.name in ('README.md','.gitattributes'):
            return hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
        return sha(p)
    return {p.relative_to(REPO).as_posix():source_hash(p) for p in [DOC_E,*code]}
def collect():
    rp_seal12.JOB=Z
    jobs=rp_seal12.jobs()
    assert len(jobs)==len(list((Z/'tasks').iterdir())) and all(t['free_min']>107000000000 for t in jobs)
    assert not any(p.is_file() for p in (Z/'work').rglob('*'))
    assert {t['module'] for t in jobs if t['exit']==0}>={'rp_verify','rp_check','rp_report','rp_menus','rp_tables','rp_chain','rp_mechanism','rp_fields','rp_resolve','rp_entry','rp_stats','rp_register'}
    assert not any(t['forced'] or t['final'] for t in jobs)
    assert not (Z/'stop.json').exists()
    return jobs
def prep():
    safe(True);physical()
    jobs=collect();table('jobs.csv',jobs)
    assert read(OUT/'review.json')['verified']
    ledger={};start=read(Z/'start.json')
    files=['start.json','scale.json','register.json.gz','combat.json','chain.json','checked.json','recount.json.gz',
           'entry/sample.json.gz','entry/ready.json','build/ready.json','build/synergy.json','main/menus-5e4f5354.json',
           'pilot/inputs.json.gz','pilot/lock.json','pilot/tapes.json','pilot/scores.json','main/tapes.json','main/scores.json']
    for k in files:ledger[k]=pin(Z/k)
    cpu=sum(t['cpu'] for t in jobs)
    index=rp_seal12.entries(Z,('closed.json','inventory.json.gz'))
    inv=stable(Z/'inventory.json.gz',index)
    out=dict(base=BASE_E,branch=start['branch'],policy=sha(POLICY),engines=start['engines'],catalog=start['catalog'],
        study=sha(SPEC),weight=read(Z/'main/scores.json')['model']['sha256'],identity='Ironclad A10 NoSL, historical fresh Legacy-A2 P0 O96 FULL',
        scale=read(Z/'scale.json'),ledger=ledger,ac_start=start['ac'],ac_end=power(),from_time=start['start'],last_job=max(t['end'] for t in jobs),workers=len(jobs),
        failed=sum(t['exit']!=0 for t in jobs),cpu=cpu,free_start=start['free'],free_min=min(t['free_min'] for t in jobs),
        active_after=max(t['final'] for t in jobs),files=len(index),bytes=sum(v[0] for v in index.values()),index=inv,
        changed_policy=False,trained=False,promoted=False)
    emit('manifest.json',out)
    print({k:out[k] for k in ('files','bytes','cpu','workers','failed','free_min','active_after','last_job')},flush=True)
def close():
    safe(True);physical();collect()
    meta=read(OUT/'manifest.json')
    assert rp_seal12.entries(Z,('closed.json','inventory.json.gz'))==obj(open_pin(meta['index']))
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=REPO,text=True).strip()==BASE_E
    info=dict(index=meta['index'],source=source(),results=rp_seal12.entries(OUT,['archive.json']),base=BASE_E,
              closed=now().isoformat(),minutes=(now()-BEGIN).total_seconds()/60,free=free(),promoted=False)
    ref=put(Z/'closed.json',info)
    emit('archive.json',dict(closed=ref,meta=info))
def verify():
    a=read(OUT/'archive.json');m=read(open_pin(a['closed']));assert m==a['meta']
    assert rp_seal12.entries(OUT,['archive.json'])==m['results'] and source()==m['source']
    assert rp_seal12.entries(Z,('closed.json','inventory.json.gz'))==obj(open_pin(m['index']))
    for ref in read(OUT/'manifest.json')['ledger'].values():open_pin(ref)
    print('verified',a['closed'],len(collect()),m['closed'],m['minutes'],free(),flush=True)
if __name__=='__main__':
    if sys.argv[1:]==['--prepare']:prep()
    elif sys.argv[1:]==['--seal']:close();verify()
    else:assert sys.argv[1:]==['--verify'];verify()
