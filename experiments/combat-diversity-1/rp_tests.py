"""Native positives from train-only archived tapes. Perturbations are diagnostics, never observations."""
from cd import *
from effects import track,summarize
from copy import deepcopy
def main():
    safe(True);config=read(Z/'design.json')['rules']
    fixture=load(read(Z/'fixtures.json')['proof'])
    examples={v['uid']:v['trace'] for v in fixture}
    checks=[]
    def verify(k,ok):
        assert ok,k
        checks.append(k)
    def parse(trace,tag='union'):
        return summarize(track(trace,config)['events'],tag)
    obj0=examples['404d6d4369b2d6f8'];g=track(obj0,config)
    verify('native_positive',parse(obj0,'exhaust')['hit']==1)
    verify('other_self_exhaust',g['events'][1]['state']=='other')
    verify('positive_juggernaut',parse(examples['11ab81d02cb5034b'],'block')['hit'])
    verify('unrelated_block',not parse(examples['e8357b0ed1203239'])['strict'])
    a=deepcopy(obj0);a['rows']=a['rows'][:13]
    verify('ends_without_C',parse(a)['no_post']==1 and not parse(a)['hit'])
    b=deepcopy(a);b['rows'][-1]['events'].insert(0,'C');b['rows'][-1]['cs']=[{}]
    verify('early_boundary',not parse(b)['hit'])
    b['rows'][-1]['events'].append('C');b['rows'][-1]['cs'].append({})
    verify('one_strictly_later_boundary',parse(b)['Cs']==1)
    b['rows'][-1]['events'].insert(-1,'feel 16 3')
    verify('duplicate_event',parse(b)['Cs']==1 and parse(b)['hit']==1)
    b['rows'][-1]['cs'].pop()
    try:parse(b)
    except AssertionError:checks.append('malformed_C_rejected')
    else:raise AssertionError
    b=deepcopy(a);b['rows'][-1]['events'][-1]='feel 16 0'
    verify('played_without_gain',not parse(b)['strict'])
    b=deepcopy(a);b['rows'][12]['events'][3]='push 16 TrueGrit 18 -1'
    verify('generated_instance',not parse(b)['strict'])
    b=deepcopy(a);b['rows'][12]['events'][4]='enter 16 false false'
    verify('did_not_enter_exhaust',not parse(b)['strict'])
    verify('illegal_native',read(Z/'pilot-open.json')['invalid']=='rejected')
    design=load(read(Z/'design.json')['maps'])
    verify('price_hold',len(design['syn'])==65430 and '2950' not in design['syn'])
    verify('price_fix','14644' in design['syn'] and load(read(U/'pool.json')['parts'][14644//512])['rows'][14644%512]['proposals'][3]['ops'][25][:5]==[4,63,152,72,80])
    emit('tests.json',dict(checks=checks,fixtures=pin(Z/'fixtures.json'),parser=sha(D1/'effects.py')))
    print(checks,flush=True)
if __name__=='__main__':main()
