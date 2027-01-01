"""Read-only acceptance predicates plus local machine provenance. No result is staged."""
from measures12 import *
import verify_gate12 as validator
def load(k):return read(W/k)
def ref(f):
    assert f.stat().st_size
    return dict(path=f.relative_to(W).as_posix(),sha256=digest(f))
def ports():
    b=read(B/'gatebook.json')
    conf=load('confirmed.json')
    registry=load('review/git.json')['index']
    code=lambda names:{n:registry[(E/n).relative_to(R).as_posix()] for n in names.split()}
    for n,h in conf['code'].items():assert digest(E/n)==h,n
    for n,h in conf['dev'].items():assert digest(W/n)==h,n
    for n,h in load('training.json')['inputs'].items():assert digest(ROOT/n)==h,n
    for n,h in conf['weights'].items():assert digest(W/'models'/n/'value.pt')==h,n
    desk=validator.collect()
    assert list(desk)==[g['id']for g in b['gates']]
    for g in b['gates']:
        name=g['id'];r=desk[name];counts,checks=r['counts'],r['checks']
        assert len(checks)==len(g['checks']),name
        for test,val in zip(g['checks'],checks,strict=True):
            if not val:raise AssertionError((name,test,val))
        assert len(counts)==len(g['minimum'])
        for (k,v),n in zip(g['minimum'].items(),counts,strict=True):
            if n<v:raise AssertionError((name,k,n,v))
    return b,code,desk
def build():
    b,code,results=ports()
    template=read(B/'receipt.template.json')
    template.update(head=HEAD,lock_sha256=digest(W/'lock.json'))
    for g in template['gates']:
        tag=g['id'];r=results[tag];suffix=W/'index'/tag
        for role in ['implementation','execution','counterexample','independent']:
            x=dict(gate=tag,role=role)
            if role=='implementation':
                x.update(code=code(r['sources']),base=HEAD,method=r['cmd'])
            else:
                paths=r[role].split()
                x.update(files=[ref(W/p)for p in paths],access='orjson.loads, decompress .gz with gzip. Tables use UTF-8. Read rows by gate ID, state, root, donor and step.')
            dst=suffix/(role+'.json')
            save(dst,x);g['evidence'][role]=ref(dst)
        rule=next(v for v in b['gates']if v['id']==tag)
        g.update(checks={k:bool(v)for k,v in zip(rule['checks'],r['checks'],strict=True)},
            counts={k:int(v)for k,v in zip(rule['minimum'],r['counts'],strict=True)},status='PASS',gap='',
            result=r['summary'],command='python -B gates12.py verify '+tag)
    trace=list(csv.DictReader((B/'TRACE.csv').read_text(encoding='utf-8-sig').splitlines()))
    assert len(trace)==20
    for row in trace:
        for name in row['F12对应项'].split(','):assert name.strip()in results
        row['实现状态']='PASS'
        row['证据和未完成项']=' '.join('index/'+s.strip()+'/independent.json'for s in row['F12对应项'].split(','))+' '+row['F12边界']
    table('TRACE',trace)
    save(W/'receipt.json',template)
def verify(tag='all'):
    b,code,desk=ports()
    assert tag=='all' or tag in desk
    receipt=read(W/'receipt.json')
    assert receipt['lock_sha256']==digest(W/'lock.json')
    assert [x['id']for x in receipt['gates']]==list(desk)
    for v,rule in zip(receipt['gates'],b['gates'],strict=True):
        if tag!='all'and v['id']!=tag:continue
        result=desk[v['id']]
        assert v['status']=='PASS' and not v['gap']
        assert v['counts']==dict(zip(rule['minimum'],result['counts'],strict=True))
        assert v['checks']==dict(zip(rule['checks'],map(bool,result['checks']),strict=True))
        assert v['result']==result['summary']
        for name,r in v['evidence'].items():
            assert digest(W/r['path'])==r['sha256']
            u=read(W/r['path'])
            assert u['role']==name and u['gate']==v['id']
            if name=='implementation':assert u['code']==code(result['sources'])
            else:assert [f['path']for f in u['files']]==result[name].split()
            for f in u.get('files',[]):assert digest(W/f['path'])==f['sha256']
            for f,h in u.get('code',{}).items():assert digest(E/f)==h
        print(v['id'],v['status'],v['counts'])
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
