"""Cold reproduction of the nested-depth trace audit."""
from spectrum8 import *
from statistics import fmean
def repro(i):
    base='spectrum/nested1'
    plan=get(base+'/design.json')
    r=plan['targets'][i]
    req,e=sample('dev',*r['req']);req['prefix']+=r['front']
    with closing(Host(plan['tag']))as host:
        x=host.ask(**req,cfg=plan['cfg']|dict(spectrum=r['pair']),once=True)
        v=x['s'];print(e['enc'],r['pair'],v['q'],v['shortlist'])
        save(f'incidents/spectrum-{i}.gz',orjson.dumps(x))
        for j,(q,head)in enumerate(v['spectrum']):
            tail=dict(v['evidence'])[j]
            for t in (q,head,tail):
                vals=[h[0]for h in t['traces']]
                print(j,len(vals),min(vals),max(vals),mean(vals),fmean(vals),sum(vals)/len(vals),t['tail'],t['sum'])
if __name__=='__main__':repro(int(sys.argv[1]))
