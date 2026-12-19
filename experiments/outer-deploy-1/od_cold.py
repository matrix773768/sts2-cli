"""Replay sealed prediction and physical choice slices before online use."""
from od_models import *
sys.path.insert(0,str(D.with_name('outer-replay-14')))
import codec14, risk9
def main():
    check()
    t=time.monotonic()
    models=nets()
    rule()
    audit={}
    old=readj(result(14,'lookback.json'))['panels'][0]
    p=RP14/'features'/f"old{old['key']}.pt"
    assert digest(p)==old['sha']
    pack=codec14.restore(torch.load(p,map_location='cpu',weights_only=True))[0]
    panel=np.load(result(12,'panel.npz'),allow_pickle=False)
    last=np.load(result(14,'rp12_held.npz'),allow_pickle=False)
    fits=[v for v in rows(14,'fits.csv') if v['pool'] in ('full','half')]
    def compare(key,a,b,i,j):
        changes=int(np.sum(i!=j))
        err=float(np.max(abs(a-b)))
        audit[key]=dict(max_error=err,different=changes,choices=i.size,values=a.size)
        print(key,changes,err,flush=True)
        assert np.isfinite(a).all() and err<.002
        if changes:
            regret=np.take_along_axis(b,i[...,None],axis=-1)[...,0]-b.min(-1)
            assert np.max(regret)<=.004
    for k in models:
        for j,(s,n) in enumerate(zip(SEEDS,models[k],strict=True)):
            pred=r.pred(n,pack).reshape(-1,2,4)
            ref=r.fingerprint9(n)
            if k=='D':
                idx,=[i for i,z in enumerate(fits) if z['pool']=='full' and z['arm']=='B' and int(z['seed'])==s and z['distinct']=='95968']
                b=last['pred'][idx,1]
                compare(f'D/{s}',pred,b,pred.argmin(-1),last['action'][idx,1,:,:,0])
            else:
                a=list(panel['models']).index(dict(V='V7',M='Mix-Card',N='Natural-Card')[k])
                b=panel['predicted'][:,a,j]
                compare(f'{k}/{s}',pred.mean(1),b.mean(1),pred.sum(1).argmin(-1),panel['selection'][:,a,j])
                audit[f'{k}/{s}'].update(max_enemy_error=float(abs(pred-b).max()))
                assert abs(pred-b).max()<.002
            audit[f'{k}/{s}'].update(hash=ref)
    bpath=ROOT/'outer-replay-9/main/design/blind.json.gz'
    d=readj(bpath)
    tasks=d['units']['primary']
    views,ix=risk9.packed(d['db'],tasks,r.catalog()[0],'cpu')
    for s,n in zip(SEEDS,models['V']):
        z={(u['id'],u['enemy']):u for u in rows(9,'predictions.csv') if u['arm']=='V7' and int(u['run'])==s}
        ref=[z[u['id'],u['enemy']] for u in tasks]
        a=r.pred(n,views[False])[np.asarray(ix[False])]
        b=np.array([json.loads(v['p']) for v in ref])
        compare('RP9/'+str(s),a,b,a.argmin(1),np.array([int(v['chosen']) for v in ref]))
    subprocess.run([sys.executable,'-B',D.with_name('outer-search-1')/'test_os1.py'],check=True)
    put(Y/'cold.json',dict(tests=audit,prior=digest(bpath),s=digest(ROOT/'outer-search-1/night01/models/dev-learn-hold.json'),
                           wall=time.monotonic()-t))
if __name__=='__main__':main()
