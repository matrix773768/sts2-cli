"""Preflight and fixed training schedule. No models selected from tournament outcomes."""
from fit12 import *
from contracts12 import failures
from contextlib import ExitStack
def pilot_model():
    src=W/'pilot/KB_joint'
    return load(src/'value.pt',read(src/'run.json')['cfg']['arch'])
@torch.no_grad()
def preflight():
    from questions12 import Q
    from public11 import THRESH
    m=pilot_model()
    d=Batch('ability','dev')
    sample=d.arr
    x=sample['x'][:32];z=sample['z'][:32];q=sample['q'][:32]
    order=torch.arange(q.shape[1]-1,-1,-1)
    ref=m(x,z,q)
    re=m(x,z,q[:,order])
    err=float((ref['mu']-re['mu']).abs().max()*80)
    assert err<.0002
    blank=F.pad(q,(0,0,0,3));assert torch.allclose(m(x,z,blank)['mu'],ref['mu'],atol=2e-6)
    u=THRESH+((9,9,0),)
    a=torch.tensor([[net.encode(Q(1,'joint',0,*t)) for t in u]])
    def patched(d,e):
        f=torch.tensor([float(any(x>=p and y>=q and z>=r for x,y,z in [(0,5,2),(d,0,e+1),(d,5,e)]))for p,q,r in u])
        return f[None,:,None]*torch.tensor([1.,1/3,1/9])
    t,v=patched(9,0),patched(6,1)
    assert torch.equal(t.mean(1),v.mean(1)) and not torch.equal(t,v)
    delta={}
    for mode in ('mean','numbers','bound'):
        m.mode=mode
        def get(u):return m(x[:1],z[:1],a,override=u)
        l,r=get(t),get(v)
        delta[mode]=[float((l[k]-r[k]).abs().max())for k in ('bound','z','mu')]
        assert all((j==0)==(mode=='mean')for j in delta[mode])
    family={}
    for i in range(1,7):
        ans=ref['f'].clone();use=q[:,:,0]==i
        ans[:,:,0][use]=1-ans[:,:,0][use]
        out=m(x,z,q,override=ans)
        family[i]=dict(usage=int(use.sum()),change=float((out['mu']-ref['mu']).abs().max()*80))
        assert family[i]['change']>0
    assert not any('witness'in k for k in m.state_dict())
    vals=Values('train',True)
    sets={}
    for k in ('value','ability','witness','pairs'):
        left,right=[read(W/f'inputs/{k}_{g}/keys.gz')for g in ('train','dev')]
        assert not {v[2]for v in left}&{v[2]for v in right}
        sets[k]=[len(left),len(right)]
    assert not {x[-1]for x in vals.keys}&{x[-1]for x in Values('dev').keys}
    assert len({vals.keys[i][2]for i in vals.ids})==50
    print(delta,family,err,sets,len(vals.ids))
    return dict(delta=delta,families=family,order=err,sets=sets,dose=len(vals.ids),tests=failures())
def freeze():
    p=preflight()
    b=read(B/'gatebook.json')
    plans=[]
    for arm in b['train_main']+b['train_extra']:
        for seed in ([120,121,122]if arm in ('KB','KA','K0')else [120]):
            plans.append(design(arm,seed,'full',540,960))
    for arm in ('KB','K0'):plans.append(design(arm,120,'half',540,960))
    files=[*sorted((W/'inputs').glob('*/*')),*sorted(E.glob('*.py')),*sorted(E.glob('*.rs')),
           W/'witness_dev.json',W/'pairs/train.json',W/'pairs/dev.json',W/'p4_train.gz',W/'p4_dev.gz',W/'pilot/KB_joint/run.json']
    lock('training',dict(start=digest(W/'start.json'),preflight=p,plans=plans,
        inputs={f.relative_to(ROOT).as_posix():digest(f) for f in files},
        selection='paired 120 anchor. step 1, 240,480,720,960, minimum pooled MAE + .6 Plan MAE + .3 pair MAE. ability-only pilot still falling 240, HP near plateau 360/480. 540+960 matches F11. 64 value rows, separate head T. TD fixed KB120 MC full. Early/late exposure by seed. Train only historical DEV-train sources.',
        query='P2/P3 deterministic prefixes up to three cards before any unstaged chance, legal stop no pending. Q5 kill or win on terminal, pressure remaining current. Paired before EndTurn I=immediate arrival at D and can deal 6 in <=2 deterministic cards on same kind slot 0, B=max block. M before endpoint input. World 0 diagnostic only, 1..8 labels.',
        extra='E12 only at C1. Independent extra native stream under frozen cheap continuation to next C/T, independent source feature. Physical aligned estimates only. Ridge shrinkage on standardized residual using training sources. No incoming evidence at D3.',
        targets='N/G/V Plan settlement, limited T independent head. Stage Hp/pay/heal/powers/energy/belt/availability/battle and tail. Mask unsupported target damage, attribution. Shift diagnostic only, no refit. No transfer questions in training.',
        costs='Expanded arch Cross width24, retain W only offline. AdamW 0.0024 decay .32 at .72. Code defines exact weights, common sampler alignment, nonfinite abort.'))
def run(n='3'):
    plan=read(W/'training.json')
    for k,v in plan['inputs'].items():assert digest(ROOT/k)==v,k
    jobs=sorted(plan['plans'],key=lambda q:(q['arm']=='TD',q['arm']!='KB',q['dose']!='full'))
    with ExitStack()as ctx:
        active=[];errors=[]
        while jobs or active:
            for ps,label in active[:]:
                if ps.poll() is not None:
                    if ps.returncode:errors.append(label)
                    print('closed',label,ps.returncode,flush=True)
                    active.remove((ps,label))
            while len(active)<int(n) and jobs:
                c=jobs[0];label=f"{c['arm']}_{c['seed']}_{c['dose']}"
                if c['arm']=='TD' and not (W/'models/KB_120_full/run.json').exists():
                    if active:break
                    raise RuntimeError('missing fixed target')
                jobs.pop(0)
                if (W/'models'/label/'run.json').exists():continue
                guard()
                f=ctx.enter_context((W/'cost'/f'{label}_{time.time_ns()}.log').open('xb'))
                ps=subprocess.Popen([sys.executable,'-B','-u',__file__,'worker',label],stdout=f,stderr=-2)
                active.append((ps,label));print('start',label,ps.pid,flush=True)
            if active:time.sleep(4)
        if errors:raise RuntimeError(errors)
def worker(label):
    c=next(c for c in read(W/'training.json')['plans']if f"{c['arm']}_{c['seed']}_{c['dose']}"==label)
    train(c,'models',label)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
