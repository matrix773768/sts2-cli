"""Read one confirmed natural Boss entrance, optionally stop on the original map edge in a clean process."""
from od_extract import *
import argparse,tempfile
def recover(seed,arm,act,execute=False):
    assert arm in ARMS and act in (1,2)
    lock=load(Y/'lock.json')
    slot=lock['seeds'].index(seed)
    source=Y/'confirm'/f'{seed}-{arm}.gz'
    if (Y/'confirm.json').exists():
        match,=[x for x in load(Y/'confirm.json')['rows'] if x[:2]==[seed,arm]]
        assert digest(source)==match[2]
    w=load(source)['world']
    assert w['world']==seed
    entries=[q for q in w['od_entries'] if q['act']==act]
    if not entries:raise ValueError('no recorded entrance for this world, arm and act')
    entry,=entries
    path=w['tape'][:entry['step']+1]
    assert path[-1]==entry['edge']
    binary=load(Y/'build.json')['binary']
    argv=A/binary['path']
    result=dict(seed=seed,arm=arm,act=act,version='v0.113.0',combat='CO1 ALL96-26121911',
                actor=binary['sha256'],state=sig(entry),prefix=sig([seed,path]),entrance=entry,
                index=list(range(len(entry['deck']))),restored=False)
    proof=D/'results'/f'rows-{slot//128}.json.gz'
    if proof.exists():
        row=load(proof)[slot%128]
        value=row['arms'][arm]['boss'][str(act)]
        assert row['seed']==seed and value['fingerprint']==result['state'] and value['prefix']==result['prefix']
    if not execute:return result
    assert digest(argv)==binary['sha256']
    policy=load(R/'configs/rep-battle-official.json')['outside']
    for k in ('combat','combat_metadata','outside','outside_metadata'):
        assert digest(A/policy[k]['path'])==policy[k]['sha256']
    data=dict(seed=seed,task='A',rng=seed,od_restore=path,eval=True,sample=False,assist=False,prune=True,local=True,upgrade=True)
    assert 'CD2_SLOT' not in os.environ
    with tempfile.TemporaryDirectory(prefix='od-restore-') as tmp:
        for k in ('combat','combat_metadata'):
            shutil.copyfile(A/policy[k]['path'],Path(tmp)/Path(policy[k]['path']).name)
        env=dict(os.environ,REP6B_OUTSIDE=str((A/policy['outside']['path']).parent))
        q=subprocess.run([argv,'stream',R/'experiments',tmp],input=orjson.dumps([data])+b'\n',
             env=env,cwd=R,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=120,check=True,
             creationflags=subprocess.CREATE_NO_WINDOW)
        assert q.stdout.strip()==b'FAST1_EPISODE_READY'
        e,=load(Path(tmp)/'episodes.json')
        assert e['entry']=={k:v for k,v in entry.items() if k not in ('step','edge','target','outcome')}
    result['restored']=True
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('world',type=int)
    p.add_argument('arm',choices=list(ARMS))
    p.add_argument('act',type=int,choices=[1,2])
    p.add_argument('--restore',action='store_true')
    c=p.parse_args()
    print(json.dumps(recover(c.world,c.arm,c.act,c.restore),ensure_ascii=False))
