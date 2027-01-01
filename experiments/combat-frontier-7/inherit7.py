"""Frozen regressions, plus F7's alternative transition implementation."""
from hub7 import *
from verify_f6 import business
def check(base='back5',forward='back6',parity='parity',write=False):
    summary=[];total=Counter()
    def record(r,mode,w,detail):
        l=w['search_log']
        row=dict(id=r['id'],baseline=mode,roots=len(l),changed=sum(bool(v.get('f6',{}).get('pick'))for v in l),
            moves=w['steps'],hp=w['settled'][0]['hp'],digest=sig(detail))
        summary.append(row)
        total[mode+'-roots']+=len(l)
        total[mode+'-changes']+=row['changed']
    for r,b in panel('f6compat'):
        a=get(W5/'paired/c'/(r['id']+'.gz'))
        z=get(W/base/'C'/(r['id']+'.gz'))
        why=compare.first(a,z)
        assert not why,why
        record(r,'F5',z['result']['world'],list(compare.decisions(z)))
    for group,label in [('f6locked',forward),('scout',parity)]:
        for r,b in panel(group):
            path=r['id']+'.gz'
            z=get(W/label/'N'/path)
            w=z['result']['world']
            if group=='f6locked':
                a=get(W6/'test/N'/path)
                h,k=business(a),business(z)
                assert h==k,compare.delta(h,k)
                record(r,'F6',w,k)
            f,g=[get(W/label/m/path)['result']['world']for m in ('F0full','F0')]
            for u in (f,g):
                assert all(u[k]==w[k]for k in ('tape','settled','status','ov_end','audit_root_public'))
            for a,m,n in zip(w['search_log'],f['search_log'],g['search_log'],strict=True):
                assert a['step']==m['step']==n['step']
                o,x,y=[e['f6']for e in (a,m,n)]
                assert o['commit']==x['commit']==y['commit']
                if 'offer'not in o:continue
                u,v=x['result7'],y['result7']
                assert x['offer']['words']==y['offer']['words']==o['offer']['words']
                for s in u['steps']:s['job']['full']=False
                assert u==v,compare.delta(u,v)
                if 'price'in o:
                    e=o['price']
                    dif=max(abs(a-b)for a,b in zip(e['values'],v['values'],strict=True)if a is not None)
                    total['maxQuoteDelta']=max(dif,total['maxQuoteDelta'])
                    assert dif<1e-4 and e['pick']==v['pick']
                    for col,d in zip(e['evidence'],v['steps'][0]['evidence'],strict=True):
                        for old,s in zip(col,d,strict=True):
                            assert old['terminal']==s['hp']and s.get('c_hp')==old['c_hp']
                            total['leaves']+=1
            record(r,'F0',g,[m['f6'].get('result7')for m in g['search_log']])
            if group=='scout':
                t,l=[get(W/label/m/path)['result']['world']for m in ('F0trace','F0lite')]
                for m,n in zip(t['search_log'],l['search_log'],strict=True):
                    x=m['f6'].get('result7');y=n['f6'].get('result7')
                    if x:
                        for job in x['steps']:
                            job['job']['full']=False
                            total['traced']+=job['n']
                    assert x==y,compare.delta(x,y)
    assert total['F5-roots']==290 and total['F6-changes']==13
    print(total)
    if write:table('INHERIT',summary)
    return total
if __name__=='__main__':check(write='write'in sys.argv)
