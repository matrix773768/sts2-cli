"""Independent witness and split reviewer. Does not import the neural training module."""
from source11 import *
from swap_f6 import paired
import numpy as np
def paths():
    # Re-derive admissibility, event and beginning-action masks using cold native transitions.
    from data11 import files,answers
    h.setup()
    keys={v['i']:v for v in read(W/'proof/examples.gz')}
    ix=read(H/'index.json');keep=[];n=0
    with closing(h.port.Paired())as obs:
        for g,p in files('dev','main'):
            x=read(p)
            for row in x['rows']:
                for u in row['cuts']:
                    j=n;n+=1
                    if j not in keys:continue
                    assert u==keys[j]['t']
                    cut=u['i']+1;b=entry(ix[x['id']]);prefix=row['tape'][:cut]
                    def independent(tape):
                        if g=='N':return obs(**h.pv.hdr(b),actions=tape,init=True)
                        return paired(obs,b,tape,x.get('step',read(OLDW/f"jobs/dev.gz")[x['i']]['step'] if g=='T'else -1),row['key'])
                    at=independent(prefix)[-1];view=at['board']
                    assert view==u['d']['board'] and at['detail']==u['d']['menu']
                    gt,w,act=answers(u)
                    if u['n'][3]:
                        assert not any(y[-1]for y in gt)and not w.any()
                        keep.append(dict(tag='capped',id=x['id'],idx=j,mask=0,checked=0,hash=sig(u)))
                        continue
                    d,bk,e=(6,5,0)if keys[j]['q']==0 else (0,10,1)
                    accepted=[];checked=[]
                    for path,dam,blk,en,hp,binding in u['paths']:
                        fr=independent(prefix+path);o=fr[-1]['board']
                        harm=view['enemies'][0]['hp']-o['enemies'][0]['hp']
                        assert (harm,o['block'],o['energy'],o['hp'])==(dam,blk,en,hp)
                        assert fr[-2]['detail'][path[-1]]==binding
                        if harm>=d and o['block']>=bk and o['energy']>=e:accepted.append(path[0])
                        checked.append((path,sig(o)))
                    eligible=[i for i,a in enumerate(at['detail'])if a.startswith('PlayCard')and i!=u['d']['mask']]
                    assert set(accepted)=={eligible[i]for i in np.flatnonzero(w[keys[j]['q']]>0)}
                    keep.append(dict(tag=keys[j]['tag'],id=x['id'],idx=j,mask=1,checked=len(checked),hash=sig(checked)))
    assert len(keep)==3
    table('W_CHECK',keep)
def stats():
    cfg=verify('CONFIRM');verify('PICKS');verify('DIAG')
    def call(script,args):
        p=subprocess.run([sys.executable,'-B',str(W/'brief'/script),*map(str,args)],cwd=E,capture_output=True,check=True)
        return orjson.loads(p.stdout)
    def checker(args):return call('f11_check.py',args)
    def capa(args):return call('f11_capability_check.py',args)
    res=dict(known=checker(['--self-test']),ability=capa(['--self-test']),config=capa(['--config',D/'RUN_LOCK.json']),swap=capa(['--audit',W/'evidence/audit.jsonl']))
    for a,b in [('KB','Plan'),('KB','KA'),('PNew','Compat')]:
        r=checker(['--battles',D/'FIGHTS.csv','--a',a,'--b',b])
        res[a+'-'+b]=r
        print(a,str(r)[:520])
    v=checker(['--moments',D/'MOMENTS.csv'])
    table0={r['state']:r for r in rows(D/'CALIBRATION.csv')}
    assert len(table0)==v['n_states']
    for e in v.pop('rows'):
        q=table0[e['state']]
        for name,k in [('var_obs','observedVar'),('mean_obs','observed'),('var_squared_error','vScore'),('corrected_mse','debias')]:
            assert abs(e[name]-float(q[k]))<1e-7
    res['moments']=v
    log(H/'checker.json',res)
    print(v['n_states'])
if __name__=='__main__':globals()[sys.argv[1]]()
