"""Cold, independent price readback. Every single-decision replan must agree with
the previously keyed physical proof and the locked response, including the ordered actions.
"""
from nbase import *
from ncp import csvtext
import numpy as np
from statistics import fmean
YARD=T/'deeper'
def main(label):
    folder=YARD/label;act=read(folder/'actual.gz');meta=read(folder/'price.json')
    assert act['stamp']==fh(folder/'price.json') and meta['code']==fh(H/'price_gate.py')
    assert meta['controls']==fh(YARD/'registered-wide.json')
    cfg=read(YARD/'registered-wide.json');reference=T/'roots'/cfg['data']
    src=read(reference/'roster.gz');assert meta['roster']==fh(reference/'roster.gz')
    assert len(src)==cfg['count']==len(act['data'])
    public=read(YARD/'wide-costs.gz')
    old=YARD/cfg['plans']
    frozen=read(old/'locked.json');assert fh(old/'replay/readback.gz')==frozen['keyproof']
    assert frozen['frozen']==fh(old/'decisions.gz')
    actions={v['i']:v for v in read(old/'decisions.gz')if v['arm']=='W'and v['dose']=='k2'}
    study=read(T/'chance/dwide/spec.gz')['roots']
    mapping={v['i']:j for j,v in enumerate(study)}
    assert len(actions)==len(study)==len(mapping)
    summary=Counter();inputs=read(old/'done.gz')['files'];table=defaultdict(list)
    for i,(x,r,y)in enumerate(zip(act['data'],src,public,strict=True)):
        assert x['i']==i==y['i']and r['master']==x['master']==y['master']
        assert r['cell']==x['cell']==y['cell']and x['label']==y['cause']
        a=x['actions']['W'];b=x['actions'][cfg['arm']]
        if i not in mapping:
            assert x['label']!='go'and x['verified']is None and a==b
        else:
            j=mapping[i];v=study[j];chosen=actions[j]
            expected=v['paths']['draw'if chosen['choose2']else'W']['path']
            assert a==v['paths']['W']['path']and b==expected
            no,path,kg=inputs[j][:3];assert no==j and fh(old/path)==kg
            m=read(old/path)
            assert m['ref']==sig(v)and x['raw']==m['base']['W']['digest']
            receipts=[]
            for dose in range(2):
                for q in ('W','draw'):
                    current=next(e for e in m['rows']if e['h']==dose and e['j']==m['points'][q])
                    receipts.append(sig([current.get(k)for k in ['key','status','tape','cs','leaves','info','hp','after','score']]))
            assert x['verified']==[m['identity'],bool(chosen['choose2']),receipts],(i,j)
            summary['replayed']+=len(receipts);summary['changed']+=int(a!=b)
        name=cfg['arm']
        assert x['extra_cpu']>=0 and x['extra_wall']>=0
        row=[x['paid']['W']/1e6,x['paid'][name]/1e6,x['extra_cpu']/1e6,(x['paid'][name]+x['extra_cpu'])/1e6,
             x['worker']['W']/1e6,x['worker'][name]/1e6,1000*x['wall']['W'],1000*x['wall'][name],1000*x['extra_wall']]
        for group in ['all','first/'+x['order'],'stage/'+r['cell'],'active'if i in mapping else'inactive']:
            table[group].append((r['master'],row))
    result=[];rk=['W','fast','addition','decision','ref_worker','worker','ref_wall','wall','side_wall']
    for key,values in sorted(table.items()):
        matrix=np.asarray([x[1]for x in values]);means=matrix.mean(0)
        donors=sorted(set(x[0]for x in values));loc={v:i for i,v in enumerate(donors)}
        z=np.zeros((len(donors),2))
        for u,v in values:z[loc[u]]+=[v[0],v[3]]
        rng=np.random.default_rng(251230)
        sample=[]
        for h in range(16):
            idx=rng.integers(len(z),size=(256,len(z)));a=z[idx].sum(1)
            assert np.all(a[:,0]>0)
            sample.extend(a[:,1]/a[:,0])
        item=dict(part=key,roots=len(values),donors=len(donors),**{k:float(v)for k,v in zip(rk,means)},
            ratio=float(means[3]/means[0]),lo=float(np.quantile(sample,.025)),hi=float(np.quantile(sample,.975)),
            worker_ratio=float(means[5]/means[4]),wall_ratio=float(means[7]/means[6]),
            ref_wall_p95=float(np.quantile(matrix[:,6],.95)),wall_p95=float(np.quantile(matrix[:,7],.95)),
            ref_wall_p99=float(np.quantile(matrix[:,6],.99)),wall_p99=float(np.quantile(matrix[:,7],.99)))
        result.append(item)
        if key in ('all','active','inactive')or key.startswith('first/'):print(key,len(values),*[round(item[k],5)for k in ('W','decision','ratio','lo','hi','worker_ratio','wall_ratio','wall_p95','wall_p99')])
    print(put(D/'WIDTH-LIVE.json',dict(inputs=fh(folder/'actual.gz'),script=fh(Path(__file__)),run=label,
           matched=summary,reference=fh(old/'replay/readback.gz'),tariff=fh(D/'WIDTH-BUDGET.json'),
           table=put(D/'WIDTH-LIVE.csv',csvtext(result)),scope='One cut per existing root, real-time choice. W vs accelerated Width plus two plan pairs when triggered. Entire policy cost including native side process; independent cold double-proof. No battle control or new evaluation games.')),summary)
if __name__=='__main__':main(*sys.argv[1:])
