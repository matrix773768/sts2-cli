"""Audit-only probes. No decisions, training or timing input flows out of this module."""
from host2 import *
def run(tag,label,kind):
    ids={'probe':[0,2,4,5,7,8,9,11,12,16,24,95],'guard':[0,2,4,8,11,21,37,85,95,105],'shadow':[16,17,19,23,24,30,32,34,36,43,45,51,64,85,95,105,109,120,125,127]}[kind]
    p=prepare(tag,label,kind=kind,ids=ids,cuts=fh(K/'cuts.gz'),code=fh(Path(__file__)))
    boot(p);pool,_=panel();records=[]
    for i in ids:
        c=read(K/'cuts.gz')[i];b=loadfight(c['r'],pool[c['r']['world_key']])
        expected=read(K/'anchors/cuts'/f"{c['i']}-{c['n']}.gz")
        scenarios={'probe':[('RC',0,3)],'shadow':[('V',0,1),('H',0,1)],
            'guard':[(a,f|1024,1)for a,f in [('RC',0),('V',0),('H',0),('H',128),('H',256),('RC',512),('V',512),('H',512)]]}[kind]
        trace=None
        for a,f,micro in scenarios:
            path=p/'proof'/f'{i}-{a}-{f}.gz'
            if not path.exists():
                cfg=dict(bb.config(a,micro=micro,extra=f),tx_force=c['line'])
                emit(path,cut(b,cfg))
            v=read(path);y=head(v);q=y['nplan'];raw=q.pop('audit2',None)
            assert strict(v,expected),(i,a,f)
            assert y['stats']['steps']==q['micro']['checks']
            if kind=='guard':
                if trace is None:trace=raw
                assert raw==trace and len(trace)==q['micro']['checks']
            records.append(dict(i=i,a=a,k=f,proof=fh(path),n=q['micro']['checks'],hist=sig(raw),hv=q.get('hv')))
        print(now(),kind,i,y['stats']['steps'],flush=True)
    emit(p/'pass.json',records)
if __name__=='__main__':run(*sys.argv[1:])
