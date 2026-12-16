"""Cold verification. Default mode runs on the tracked files only and requires NumPy.
--local additionally needs the original lab and CPU inference. --deep rehashes all private bytes.
No branch creates, restores or removes an asset.
"""
from pathlib import Path
from hashlib import sha256
import json,gzip,csv,sys
import numpy as np
import reference12 as independent
HERE=Path(__file__).resolve().parent
OUT=HERE/'results'
def load(p):
    b=p.read_bytes()
    return json.loads(gzip.decompress(b) if p.suffix=='.gz' else b)
def digest(p):return sha256(p.read_bytes()).hexdigest()
def csvrows(name):
    with (OUT/name).open(encoding='utf8',newline='') as f:return list(csv.DictReader(f))
def public():
    if (OUT/'manifest.json').exists():
        gold=load(OUT/'manifest.json')
        assert gold=={p.name:digest(p) for p in OUT.iterdir() if p.is_file() and p.name!='manifest.json'}
    independent.self_test()
    z=independent.verify(OUT/'panel.npz')
    r=load(OUT/'primary.json')
    assert set(z)==set(r)
    for k,v in z.items():
        if k in ('passes','assigned','eligible','locked','partial','unlocked'):assert v==r[k]
        elif k!='worlds':np.testing.assert_allclose(v,r[k],rtol=0,atol=1e-11)
    paired=csvrows('paired_worlds.csv')
    assert len(paired)==len(r['worlds'])==z['eligible']
    for x in paired:
        s=x['seed'];u=z['worlds'][s]
        np.testing.assert_allclose(u,r['worlds'][s],rtol=0,atol=1e-11)
        np.testing.assert_allclose(u,[float(x['fold_A']),float(x['fold_B'])],rtol=0,atol=1e-11)
        assert abs(float(x['hp'])-np.mean(u))<1e-11
    primary,=[x for x in csvrows('effects.csv') if x['candidate']=='Mix-Card' and x['control']=='V7']
    assert primary['confirmed']==str(z['passes'])
    np.testing.assert_allclose([float(primary[k]) for k in ('hp','low','high','dead_pp')],
                               [z['hp'],*z['interval'],z['mortality_pp']],atol=1e-11,rtol=0)
    assert len(csvrows('denominators.csv'))==z['assigned']
    freeze=load(OUT/'frozen.json')
    cfg=freeze['rules']
    audit=load(OUT/'audit.json')
    assert audit['rules']==freeze['rule_hash']
    for k,v in cfg['scripts'].items():assert digest(HERE/k)==v
    assert digest(HERE.parents[1]/'docs/outer-replay-12-contract-v3.md')==cfg['protocol']
    curves=csvrows('curves.csv')
    models=csvrows('models.csv')
    assert len(models)==12 and len(curves)==len(models)*9
    for x in models:
        sub=[v for v in curves if v['arm']==x['arm'] and v['seed']==x['seed']]
        b=min(sub,key=lambda v:(float(v['dev_cost']),int(v['step'])))
        assert b['selected']=='True' and b['step']==x['chosen_step']
        count=4 if x['arm']=='Mix-K4' else 1
        assert int(x['n'])*count==audit['train']['T']
    print('public tables, locked rules and independent statistic OK',z['eligible'],z['hp'],z['interval'],flush=True)

def local():
    from domain12 import JOB,POLICY,CONTRACT
    from rp_cross12 import verify
    from rp_report12 import raw_panel
    assert verify()==load(OUT/'audit.json')
    choices=load(JOB/'model/predictions.json.gz')['main']['rows']
    with np.load(OUT/'panel.npz',allow_pickle=False) as d:
        p=d['predicted'];y=d['net'];bad=d['dead']
        assert len(choices)==len(y)
        models=d['models'].tolist()
        for i,g in enumerate('AB'):
            results,_=raw_panel(g)
            for j,row in enumerate(choices):
                q=row['question']
                np.testing.assert_array_equal(p[j],[row['hp'][name] for name in models])
                for k,e in enumerate(q['enemies']):
                    obs=results[q['id'],e]
                    np.testing.assert_array_equal(y[j,i,k],obs[...,0])
                    np.testing.assert_array_equal(bad[j,i,k],obs[...,1])
    if (JOB/'closed.json').exists():
        seal=load(JOB/'closed.json')
        assert digest(CONTRACT)==seal['contract'] and digest(POLICY)==seal['policy']
    print('local predictions, original receipts and world separation OK',flush=True)

def deep():
    from domain12 import JOB,HEAD,POLICY,CONTRACT,sealed
    from rp_seal12 import entries
    sealed()
    seal=load(JOB/'closed.json')
    assert seal['base']==HEAD and seal['policy']==digest(POLICY) and seal['contract']==digest(CONTRACT)
    assert seal['storage']==digest(HERE.parents[2]/'storage-1a/closed.json')
    assert seal['manifest']==digest(OUT/'manifest.json') and seal['inventory']==digest(JOB/'inventory.json.gz')
    assert not seal['automatic_promotion'] and seal['active_after']==0
    assert {p.name:digest(p) for p in HERE.glob('*.py')}==seal['code']
    gold=load(JOB/'inventory.json.gz')
    assert gold==entries(JOB,['closed.json','inventory.json.gz'])
    print('deep hashes and exact file set OK',len(gold),digest(JOB/'closed.json'),flush=True)
if __name__=='__main__':
    assert __debug__ and set(sys.argv[1:])<=set(['--local','--deep'])
    public()
    if '--local' in sys.argv:local()
    if '--deep' in sys.argv:deep()
