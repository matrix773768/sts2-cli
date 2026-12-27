"""Intersect only valid intervals on exactly equal public states. Preserve
the configuration producing the smallest upper endpoint and its entire policy."""
from inter8 import *
def band(s):
    h=s['upper']
    if h is None:return 'unbound'
    if h==s['lower']:return 'exact'
    if h-s['lower']<=2*s['unit']:return 'two'
    return 'wide'
def ladder(tag,source,names):
    tracks=[read(Z/f'bounds/{label}.gz')for label in names]
    assert all((r['tag'],r['source'])==(tag,source)for r in tracks)
    for rows in zip(*(t['data']for t in tracks),strict=True):
        r=rows[0]
        assert all((v['idx'],v['unit'],v['rank'],v['q'])==(r['idx'],r['unit'],r['rank'],r['q'])for v in rows)
        out={n:r[n]for n in ['idx','rank','q','unit','actual']}
        out.update(lower=0,upper=None,finite=None,two=None,ns=0,lsrc=names[0],usrc=None)
        for v,name in zip(rows,names):
            out['ns']+=v['ns']
            if v['lower']>out['lower']:
                out.update(lower=v['lower'],lsrc=name)
            if v['upper']is not None and (out['upper']is None or v['upper']<out['upper']):
                out.update(upper=v['upper'],first=v['first'],usrc=name,config=v['config'])
            status=band(out)
            if status!='unbound' and out['finite']is None:out['finite']=out['ns']
            if status in ('exact','two')and out['two']is None:out['two']=out['ns']
            assert out['upper']is None or out['lower']<=out['upper']
        yield dict(out,status=band(out))
def run(tag,name,source,*names):
    preflight();stops=read(Z/f'stops/{source}.gz')['stops']
    rows=list(ladder(tag,source,names));saved=[]
    with worker8(tag)as u:
        for v in rows:
            t=stops[v['idx']];assert t['rank']==v['rank']
            if v['upper']is None:continue
            g,s=subject(t)
            p,pi=point8(u,g,s,v['config'],True)
            assert p['upper']==v['upper'] and p['first']==v['first']
            saved.append([v['idx'],pi])
    print('size',len(rows),len(saved),sum(len(pi)for _,pi in saved),max(len(pi) for _,pi in saved))
    for label in ['exact','two','wide','unbound']:
        v=[t for t in rows if t['status']==label]
        print(label,len(v),sum(not stops[t['idx']]['old']for t in v),sum(1 for t in v if t['upper']))
    for k in ['finite','two']:
        v=sorted(t[k]/1e6 for t in rows if t[k]!=None)
        print(k,len(v),median(v),v[19*len(v)//20],max(v))
    save(f'proof/{name}.gz',dict(tag=tag,source=source,names=names,rows=rows,witness=saved))
if __name__=='__main__':run(*sys.argv[1:])
