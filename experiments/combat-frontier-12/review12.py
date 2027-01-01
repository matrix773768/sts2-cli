"""Second reader. No trainer, production label function, scoring or game decision calls."""
from lab12 import *
import net12 as net
from net12 import np,torch
def model(path):
    rec=read(path/'run.json')
    assert digest(path/'value.pt')==rec['sha']
    m=net.Model(**rec['cfg']['arch'])
    weights=torch.load(path/'value.pt',weights_only=True,map_location='cpu')
    assert not any('witness'in k for k in weights)
    m.load_state_dict(weights);return m.eval()
def data(name,g):
    d=W/'inputs'/f'{name}_{g}'
    return read(d/'keys.gz'),{p.stem:torch.from_numpy(np.load(p,mmap_mode='c'))for p in d.glob('*.npy')}
def calc(m,d,cols,mask=False):
    out=defaultdict(list)
    for lo in range(0,len(d['x']),128):
        at=slice(lo,lo+128)
        res=m(d['x'][at],d['z'][at],d['q'][at],mask=mask)
        for name in cols:out[name].append(res[name].numpy())
    return {k:np.concatenate(v) for k,v in out.items()}
def delta(y,p):return float(np.mean(np.abs(y-p),dtype=float))
@torch.inference_mode()
def score():
    guard()
    names,d=data('value','dev');items,h=data('ability','dev')
    groups=defaultdict(list)
    for i,row in enumerate(names):
        if row[6]==0:groups[row[1],row[3],row[5]].append(i)
    a,b=zip(*[(is_[0],i)for is_ in groups.values()for i in is_[1:]])
    src=np.array([int(x[1]=='T')for x in names]);ix=np.arange(len(names))
    results=[];orders={};initial={}
    for cfg in read(W/'training.json')['plans']:
        arm,seed,dose=cfg['arm'],cfg['seed'],cfg['dose'];tag=f'{arm}_{seed}_{dose}'
        path=W/'models'/tag;rec=read(path/'run.json')
        assert rec['cfg']==cfg and orders.setdefault((seed,dose),rec['order'])==rec['order']
        assert initial.setdefault(seed,rec['init_sha'])==rec['init_sha']
        assert rec['chosen']==min((x for x in rec['curve']if x['phase']),key=lambda x:x['metrics']['criterion'])['i']
        assert rec['grad']['value.2.weight']>0
        if cfg['w']:assert rec['grad']['W']>0
        if arm not in ('noP4','K0'):assert rec['counts']['p4_grad']>0
        m=model(path);t=time.perf_counter()
        val=calc(m,d,('mu','var','z','target'))
        elapsed=time.perf_counter()-t
        err=(val['mu'][ix,src]-d['y'].numpy())*80
        pred=np.array(err,dtype=float)
        def masked(key,ref,w):
            diff=np.abs(val[key]-d[ref].numpy())
            return float(np.average(diff,weights=d[w].numpy()))
        check=dict(mae=float(np.mean(abs(pred))),plan=float(np.mean(abs(pred[src==0]))),
            pair=float(np.mean(abs(pred[list(a)]-pred[list(b)]))),stage=masked('z','stage','zm'),target=masked('target','target','tm'))
        ans=calc(m,h,('f',))['f']
        check['brier']=float(np.average((ans[:,:,0]-h['f'][:,:,0].numpy())**2,weights=h['f'][:,:,3].numpy()))
        assert max(abs(check[k]-rec['metrics'][k])for k in check)<.0001,(tag,check,rec['metrics'])
        keys=read(path/'used.gz')
        if dose=='half':
            v=read(W/'inputs/value_train/keys.gz')
            assert len({v[i][2]for i in keys['value']})==50
        results.append(dict(run=tag,arm=arm,seed=seed,dose=dose,steps=cfg['steps'],checkpoints=sum(x['phase']==1 for x in rec['curve']),
            config_sha256=sig(cfg),weights_sha256=rec['sha'],dev_hp_mae=check['mae'],time=elapsed,selected=rec['chosen'],train=rec['wall'],**check))
        print(tag,round(check['plan'],3),round(check['pair'],3),flush=True)
        save(W/f'review/outputs/{tag}.gz',dict(**val,f=ans))
    save(W/'review/training.json',results)
def independent_p4():
    counts=Counter()
    for g in ('dev','train'):
        for r in read(W/f'p4_{g}.gz'):
            v=read(W/f"pairs/{g}/{r['root']}.gz")
            target=r['target'];diff=np.zeros(3)
            for side,(name,samples) in enumerate(r['trials']):
                assert len(samples)==8
                for world,key,arrived,value,witness in samples:
                    a=v['z'][2*world+side];assert a['key']==key and a['side']==side and a['world']==world
                    assert key!=v['z'][side]['key']and a['arrived']==arrived
                    answer=None
                    f=a['nodes']
                    if arrived and f[0]['b']['enemies']and f[0]['b']['enemies'][0]['kind']==target:
                        hp=f[0]['b']['enemies'][0]['hp']
                        if not 0<hp<1000000:counts['absent_target']+=1
                        values=[x['b']['block']for x in f if 0<hp<1000000 and 'b'in x and not x['b']['choice']and x['b']['enemies']
                            and x['b']['enemies'][0]['kind']==target and hp-max(0,x['b']['enemies'][0]['hp'])>=6]
                        answer=max(values,default=None)
                    assert answer==value,(r['root'],world,answer,value)
                    if answer!=None:
                        diff+=np.array([1,value,value**2])*(1-2*side)/8
                        node=0
                        for j in witness:node=next(i for i,x in enumerate(f)if x.get('p')==node and x['a']==j)
                        assert f[node]['b']['block']==value
                    counts['sides']+=1
            assert np.allclose(diff,r['delta'],atol=1e-9)
            counts[g]+=1
    print(counts)
    save(W/'review/p4.json',counts)
if __name__=='__main__':globals()[sys.argv[1]]()

