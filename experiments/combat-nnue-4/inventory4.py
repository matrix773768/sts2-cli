"""Crosschecks over coverage, cost meters and audit evidence."""
from series4 import *
def cost_rows():
    out=[];totals=Counter()
    for folder in sorted((OUT/'labels').iterdir()):
        z=get(f'review/{folder.name}.gz')
        assert z['reader']==pin(executable('reader'))
        for name,h in z['files'].items():assert digest(folder/name)==h
        assert z['spec']==pin(folder/'spec.gz')
        totals.update(z['summary'])
        out.append(dict(label=folder.name,**{k:z['summary'].get(k,0) for k in ['all_rows','rows','replayed','choices','cuts','cuts_reproduced','late_cuts','rational']}))
    table('LABEL_AUDIT.csv',out)
    assert totals['cuts']==totals['cuts_reproduced'] and totals['rational']==2782
    save('review/labels.json',totals)
    return totals
def checks():
    cfg=valid()
    totals=cost_rows()
    info={}
    for group in ['L','R','H']:
        z=get('cold/'+group+'/summary.json')
        assert z['incomplete']==0
        info[group]=z
        print(group,z)
    info['native']=get('cold/native/summary.json')
    info['labels']=totals
    info['features']=get('review/features.json')
    info['world_count']=get('pool.gz')['train']
    info['admitted_again']=get('cold/admission.json')['verified']
    info['checked_prefixes']=len(get('cold/training.json'))
    assert info['features']['n']==407788 and info['admitted_again']==272 and info['checked_prefixes']==128
    assert sum(info[k]['runs'] for k in ['L','R','H'])==144224
    save(DOC/'AUDIT.json',info)
    print('checks',totals)
if __name__=='__main__':checks()
