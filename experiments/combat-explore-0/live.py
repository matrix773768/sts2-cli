from explore import *
import arena,paired
from arena import nv,Finalize,ProcessPoolExecutor,cpu
def runtime_e():
    p=Z/'work'/f'{os.getpid()}-{time.time_ns()}';p.mkdir(parents=True);return p
def setup_e(layer=False):
    arena.runtime=runtime_e
    arena.setup({W:WEIGHT['ckpt']})
    assert nv.LAB.ids[W]==WEIGHT['hash']
    if layer:
        rr=paired.rr;ref=read(legacy.D/'layered-v1/artifact.json')['binary']
        rr.LAYER=rr.Proof(open_pin(ref),False)
        Finalize(None,rr.LAYER.close,exitpriority=24)
def entry(j):
    p=Z/'entries'/f'{j}.json.gz'
    x=obj(p)
    assert x['index']['partition']=='train'
    f=dict(room=x['room'],enc=x['encounter'],boss=2 if x['room']=='Boss' else 0,floor=x['floor'])
    x['job']=dict(nv.fight_job(x['seed'],x['prefix'],f),act=2)
    return x
def present(task):
    phase,j=task;safe()
    dest=Z/phase/'worlds'/f'{j}.json.gz'
    if dest.exists():return pin(dest)
    r=entry(j);answers={}
    try:
        for n in sorted(['P0',W],key=lambda n:sig(['CE0-live',j,n])):
            answers[n]=arena.battle(r,n)
            assert answers[n]['world']['audit_root_public']['board']==r['opening']
        assert answers[W]['world']['audit_root_public']==answers['P0']['world']['audit_root_public']
        return put(dest,dict(j=j,entry=pin(Z/'entries'/f'{j}.json.gz'),a=answers))
    except Exception:
        print(j,traceback.format_exc()[-1050:],flush=True)
        put(Z/'errors'/f'{j}-{time.time_ns()}.json.gz',dict(j=j,partial=answers,reason=traceback.format_exc()))
        raise
def selected(phase):
    a=read(Z/'sampling.json')['phases'][phase]
    if phase=='pilot':return a
    return a[:read(Z/'scale.json')['n']]
