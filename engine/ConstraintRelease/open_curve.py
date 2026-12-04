"""Frozen-open budget curve using the previously frozen REP-12C engine with probes disabled."""

from contract import ASSET, OUT, read, write
from crs_diagnose import parallel
from crs_panel import panel, summarize
from crs_runtime import Policy, archived_dev, endpoint_signature, new_roots


def parity(policy,entries):
    jobs=[dict(q,detail=True,one_step=True) for q,_ in entries[::max(1,len(entries)//48)][:48]]

    def run(chunk):
        a,_,_=policy.run_arm('A',chunk,32,True)
        b,_,_=policy.run_arm('O',chunk,32,True)
        records=[]
        for q,x,y in zip(chunk,a,b,strict=True):
            left,=x['search_log'];right,=y['search_log']
            assert left['options']==right['options'],(q['seed'],'options')
            assert left['has_reference']==right['has_reference'],(q['seed'],'reference')
            assert left.get('chosen')==right.get('chosen'),(q['seed'],'deploy')
            assert x['rows'][0]['native']==y['rows'][0]['native'],(q['seed'],'execute')
            if 'scored' in left:
                assert left['scored']['raw']==right['scored']['raw'],(q['seed'],'scores')
            records.append(dict(world=q['seed'],offset=len(q['prefix']),route_count=len(left['options']),
                action=x['rows'][0]['native'],exact_menu=endpoint_signature(left['options'])))
        return records
    records=parallel(run,jobs,8,8)
    return records


def merge(stage):
    main=read(OUT/(stage+'.json'));extension=read(OUT/(stage+'-open.json'))
    data=[]
    for label, value in list(main['arms'].items())+list(extension['arms'].items()):
        index=read(ASSET/value['artifact']['path'])
        rows=[r for artifact in index['blocks'] for r in read(ASSET/artifact['path'])['rows']]
        data.append((label,rows,value['costs'],value['artifact']))
    paired=summarize(data)
    write(OUT/(stage+'-expanded.json'),dict(paired,secondary_open_curve=True))


def run():
    reference=archived_dev()
    sample=parity(Policy(),reference)
    policy=Policy()
    contract=dict(parity_roots=len(sample),scope='Previously frozen REP-12C executable, probe=false and alpha=0; A remains frozen',
                  checks=sample,raw_open=policy.open_curve_pin, frozen_A=policy.contract['frozen']['open'],extra_caps=[48,64,96])
    path=OUT/'open-curve-contract.json'
    if path.exists():assert read(path)==contract
    else:write(path,contract)
    for stage,entries in [('developer',reference),('supplement',new_roots('supplement',96))]:
        panel(stage+'-open',entries,[(f'O{cap}','O',cap) for cap in contract['extra_caps']])
        merge(stage)
