"""Prior commitments, separation and software checks on engineering worlds."""
from playrun import *
from copy import deepcopy

def fixed():
    verify()
    assert get('registry.json')==registry()
    pin=read(OUT.parent/'reserved.json')
    assert pin['sha']==get('start.json')['registry']==digest(OUT/'registry.json')
    assert pin['worlds']==get('registry.json')['worlds']
    assert digest(relay())==get('build/relay1/pin.json')['binary']['sha256']
    assert not git('diff','--cached','--name-only')

def freeze(phase):
    fixed()
    ctrl=get('relaycheck.json')
    assert ctrl['relay']==digest(relay())and len(ctrl['rows'])==2
    checks=Counter();rejected=[]
    r=get('registry.json')['worlds']['trial']
    for i in range(len(r)):
        pair=[]
        for m in 'PT':
            a=get(slot(phase,m,i));x=a['result'];w=x['world']
            cold=get(f'audit/{phase}/{i:04}.json')['arms'][m]
            assert cold['sha']==digest(OUT/slot(phase,m,i))
            assert cold['counts']['verified_battles']==len(x['fights'])
            assert x['valid']and w['world']==r[i]['seed']and a['phase']==phase
            assert x['proof']['actual']and x['proof']['outside']
            validate(w,x['fights'],True)
            first=x['fights'][0];pair.append((first['public'],w['tape'][:first['offset']]))
            checks[m]+=len(x['fights'])
            checks[m+'_ns']+=x['elapsed_ns']
            checks[m+'_bytes']+=(OUT/slot(phase,m,i)).stat().st_size
            for f in x['fights']:
                z=f['result']
                if m=='P':assert z['arm']=='P' and all(k<=192 for k in z['steps'])
                else:
                    assert z['arm']=='T' and z['backend']in ('native','v30')
                    checks[z['backend']]+=1
            if i==0:
                for bad in ('hp','action','ticket'):
                    copy=deepcopy(w)
                    if bad=='hp':copy['settled'][0]['hp']+=1
                    elif bad=='action':copy['tape'][first['offset']]+=1
                    else:copy['ov_fights'][0]['step']+=1
                    try:validate(copy,x['fights'],True)
                    except AssertionError:rejected.append([m,bad])
                    else:raise AssertionError(bad)
        assert pair[0]==pair[1]
    assert len(rejected)==6 and checks['native'] and checks['v30']
    lock=dict(at=now(),policy=FROZEN,head=HEAD,code={k:v for k,v in pins().items() if k in ('corerun.py','job.py','playrun.py','relaybuild.py','lockrun.py')},
         initial_checks=pins(),relay=digest(relay()),registry=digest(OUT/'registry.json'),
         phase=phase,checks=checks,negative=rejected,n=512,
         arms=['P','T'],domain='0.113.0 Ironclad A10, NoSL through Act 2. P2 both arms. W-safe@192 vs TREE-10 confirm1.',
         rule='512 assigned pairs. Primary difference in confirmed Boss2Clear on all assignments. Unknowns separate, no replacement. Report full-pair sensitivity, missing-outcome bounds, paired bootstrap 9999, exact two-sided McNemar. Secondary first-act pass and reach of second boss. No tuning, no crossover, no interim selection.',
         draws=9999,seed=970133)
    info('frozen',checks,save('freeze.json',lock))
if __name__=='__main__':freeze(sys.argv[1])
