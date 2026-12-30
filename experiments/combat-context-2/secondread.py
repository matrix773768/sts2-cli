"""Second reader. No treatment driver, analysis module or policy call."""
from activeenv import *
import csv,math,random,runpy
from collections import defaultdict
from statistics import mean
def table(k):return list(csv.DictReader((DOC/(k+'.csv')).read_text('utf8').splitlines()))
def prior():
    proofs={}
    for p in ('WITNESS','SOLO','DECISIONS','BINDINGS'):
        f=cx.DOC/(p+'.csv');proofs[p]=digest(f)
        data=list(csv.DictReader(f.read_text('utf-8-sig').splitlines()))
        for key,i in [('w1831Boss-2',25),('w0742Normal-1',4)]:
            if p=='WITNESS':
                t,=[z for z in data if z['key']==key and z['role']=='target'and int(z['row'])==i]
                proofs[key]=dict(prior=[z[2]for z in json.loads(t['menu'])],joint=json.loads(t['bills']),
                    shallow=int(t['first']),best=int(t['best']))
            if p=='SOLO':
                cols=[z for z in data if z['key']==key and int(z['i'])==i and z['side']=='0']
                u=proofs[key]
                assert len(cols)==3 and u['prior']==[float(z['base'])for z in cols]and u['joint']==[float(z['bill'])for z in cols]
                u.update(solo=[float(z['deep'])for z in cols],work=[int(z['charged'])for z in cols])
            if p=='BINDINGS':
                proofs[key]['binding']=[x['bindings']for x in data if x['key']==key]
        if p=='DECISIONS':
            pair={z['m']:[int(z['pre']),int(z['post'])]for z in data if z['key']=='w0582Weak-0'and z['label']=='trial'and z['m']in ('same','V4')}
            assert pair=={'same':[2,1],'V4':[3,1]}
            proofs['w0582Weak-0']=pair
    return proofs
def control():
    from auditpoints import group,once
    result={label:group(label)for label in ['medium','trial']}
    c=Counter()
    for p in sorted((OUT/'shadow').glob('*.gz')):
        s=get(p.relative_to(OUT))['runs']
        norm=get('trial/'+p.name)['runs']
        for m,v in s.items():
            a=v['s'];b=norm[m]['s']
            assert all(a[k]==b[k]for k in ('menu','j','nodes','commits','risk','columns','fuel','steps'))
            left=(a['ss']or{}).get('orders',[])
            right=(b['ss']or{}).get('orders',[])
            coords=set()
            for t,u in zip(left,right,strict=True):
                assert all(t.get(k)==u.get(k)for k in ('order','before','after','snap','hit','size','leading'))
                once(t,m,c,True)
                if 'paid'in t:
                    item=t['table'][t['order']]
                    filtered,=u['table']
                    assert item[:5]==filtered[:5]
                    if item[3][1]:
                        coord=item[1],t['hit'][0]
                        assert coord not in coords;coords.add(coord)
                        assert item[-1]==filtered[-1]
                    elif m.startswith(('joint','shuffle','mask')):assert item[-1][:-1]==filtered[-1][:-1]
                    # Replace future labels, measured execution time and backup with canaries.
                    # Recompute ordering from the sealed candidates, prior to accessing a receipt.
                    scratch=dict(t,hit='unpaid',paid=None,after='unavailable',leading=-1)
                    eligible=[v for v in scratch['table']if bool(v[3][1])==m.startswith('open')]
                    assert max(eligible,key=lambda x:(x[4],x[0]))[0]==scratch['order']
                    c['canary']+=1
            c['comparisons']+=1
        c['roots']+=1
    assert c['roots']==len(get('trial-bound.json')['items'][::8])==10
    for f in (OUT/'rollback').glob('*.gz'):
        x,y,z=[r['s']for r in get(f.relative_to(OUT))['runs']]
        rec=y['ss']['orders'][0]
        assert rec['before']==rec['after']and rec['paid'][0:2]==[False,1]and rec['paid'][2]>0
        assert x['j']==z['j']and x['menu']==z['menu']and x['columns']==z['columns']
        c['interrupted']+=1
    assert c['interrupted']==3
    result.update(prior=prior(),shadow=c)
    return result
def scores(study,seen):
    import numpy as np
    cfg=get(study+'-bound.json')
    contrast={x['key']:x for x in table('ROOTS')if x['study']==study}
    assert len(cfg['items'])==len(contrast)
    records=[];map1=defaultdict(list);c=Counter()
    for t in cfg['items']:
        k=t['key'];info0=contrast[k]
        assert digest(OUT/study/(k+'.gz'))==t['input']
        x=get(study+'/'+k+'.gz')
        assert x['r']==t['r']and info0['donor']==t['r']['donor']
        if study=='trial':
            assert digest(OUT/'freeze.json')==x['freeze']
            inv=get('inverse/'+k+'.gz')
            assert inv['order']==[m for m in x['order'][::-1]if m in get('freeze.json')['inverse']]
            for m in inv['order']:
                assert all(inv['runs'][m]['s'][v]==x['runs'][m]['s'][v]for v in ('j','menu','fuel','columns','risk'))
                c['clock']+=1
        labels={}
        for m in cfg['modes']:
            s=x['runs'][m]['s'];path=s['menu'][s['j']][0];j=t['menu'].index(path)
            labels[m]=sha(raw([x['r']['prefix'],x['r']['at'],x['r']['idx']+1,path]))
            assert j==t['post'][m]
            if t['ids']:assert labels[m]==t['bindings'][str(j)]
        assert bool(t['ids'])==(len(set(labels.values()))>1)
        elem=dict(root=k,donor=t['r']['donor'],forks=labels)
        for b,num in enumerate(cfg['n']):
            ids=[t['starts'][b]+(i<<12)for i in range(num)]
            assert len(ids)==len(set(ids)) and not set(ids)&seen and all(v%4096==0 for v in ids)
            seen.update(ids)
            if not t['ids']:continue
            vals={t['bindings'][str(j)]:[]for j in t['ids']}
            tested=0
            for off in range(0,num,4):
                file=f"{k}-{b}-{off:02}.gz"
                z=get(f'{study}-score/'+file)
                assert not z['roll']and z['menu']==t['menu'] and z['start']==ids[off]and z['ids']==t['ids']
                for vec in z['runs']:
                    assert len(t['ids'])==len(vec)
                    for j,v in zip(t['ids'],vec):
                        hp,paid,acts,steps,draw,drink,h,ns,ply=v
                        assert type(hp)==int and 0<=hp<=255 and paid>=0 and acts>=steps>=1 and 0<=draw<4096 and not ply
                        vals[t['bindings'][str(j)]].append(hp+48 if hp else 0)
                        c['scores']+=1
                if (OUT/f'{study}-again'/file).exists():
                    ref=get(f'{study}-again/'+file)
                    assert ref['ids']==t['ids'][::-1]and ref['start']==ids[off]
                    for i,l,r in zip(t['ids'],z['runs'][0],ref['runs'][0][::-1],strict=True):
                        assert l[:7]==r[:7]and r[-1][0][0]==t['menu'][i]
                        c['inverted']+=1
                    tested+=1
            assert tested==1
            elem[('select','score')[b]]=dict(ids=list(map(str,ids)),u=vals)
        if t['ids']:
            delta=mean(elem['score']['u'][labels['joint4']])-mean(elem['score']['u'][labels['rank']])
        else:delta=0.
        assert abs(delta-float(info0['du_vs_rank']))<1.e-9
        map1[t['r']['donor']].append(delta);records.append(elem)
    fn=runpy.run_path(str(OUT/'kit/checks/score_forks.py'))['score']
    recheck=fn(records,base='rank',trial='joint4',repeats=8192,seed=451907)
    # Replay bootstrap in donor blocks, independently of the report implementation.
    ref,=[r for r in table('COMPARISONS')if r['study']==study and r['arm']=='joint4'and r['against']=='rank']
    groups=[map1[k]for k in sorted(map1)]
    obs=[v for g in groups for v in g]
    assert abs(mean(obs)-float(ref['mean']))<1e-8 and abs(mean(obs)-recheck['trial_minus_base'])<1e-6
    assert abs(mean(map(mean,groups))-float(ref['donor']))<1.e-8
    n=len(groups)
    draws=np.random.default_rng(451907).integers(n,size=n*8192).tolist()
    res=sorted(sum(sum(groups[j])for j in draws[i:i+n])/sum(len(groups[j])for j in draws[i:i+n])for i in range(0,len(draws),n))
    for name,frac in [('lo',.025),('hi',.975)]:
        k=frac*8191;p=int(k);v=res[p]+(res[p+1]-res[p])*(k-p)
        assert abs(v-float(ref[name]))<1.e-8
    loo=[mean(v for j,t in enumerate(groups)if j!=i for v in t)for i in range(n)]
    assert abs(min(loo)-float(ref['loo_min']))<1.e-8 and abs(max(loo)-float(ref['loo_max']))<1.e-8
    return dict(tool=recheck,raw=c)
if __name__=='__main__':
    if sys.argv[1]=='control':
        result=control();info(result['shadow'],save('auditpoints.json',result))
    elif sys.argv[1]=='scores':
        seen=set();answer={label:scores(label,seen)for label in ('trial','medium')}
        info(answer,save('auditpay.json',answer))
