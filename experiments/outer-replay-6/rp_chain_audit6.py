"""Only the native rows. Keep chain accounting separate from the fixed-menu endpoint scores."""
from domain6 import *
from rp_export6 import dump,DES
from rp_single5 import request,point,DEFAULT,result_check
from rp_batch5 import origin
from rp_pool5 import put5
from rp_check4 import accounted
from rp_marks import label
from rp_chain import stream
from collections import Counter,defaultdict
from statistics import fmean

BASELINE=JOB/'retention'

def actual(d):
    assert d['verified'] and not d['result']['invalid'] and d['identity']=='O96-SF8'
    assert d['status'] in ('Death','Victory')
    accounted(d['search'],d)
    assert d['proof']['extra']['victory']==(d['status']=='Victory')
    return label(d)

def continuous(t):
    assert (int(t['key']),t['actor'])==stream(t['tag'],t['seed'],t['index'])
    d=read(open_pin(t['ref']))
    raw=actual(d)
    assert t['win']==(d['status']=='Victory') and t['profile']==d['search']
    assert d['policy_seed']==t['actor'] and d['draw'][2]==int(t['key'])
    assert sig(raw)==sig([v['mark'] for v in t['bouts']]) and sig(d['world']['tape'])==t['trace']
    return raw

def detail(stage,key,marks):
    a=marks[0]
    b=marks[1] if len(marks)>1 else None
    return dict(phase=stage,key=key,enc=a['enemy'],hp=a['hp'],first=int(a['won']),end=a['end'],z1=a['z'],
            final=b['enemy'] if b else None,carry=b['hp'] if b else None,belt=len(b['belt']) if b else None,
            z2=b['z'] if b else None,stage2=b['stage'] if b else None,wins=int(bool(b and b['won'])))

def check_group(name):
    path=BASELINE/(name+'.json.gz')
    a=read(path)
    old={}
    counts=Counter()
    rows=[]
    seen=set()
    for ref in a['records']:
        r=read(open_pin(ref))
        s=r['source']
        key=s['key']
        if key not in old:
            d=origin(s)
            q=point(d['world'])
            old[key]=(d['seed'],q,d['world']['tape'])
        seed,q,tape=old[key]
        for z in r['results']:
            k=z['k']
            ident=(key,r['mode'],k)
            assert ident not in seen
            seen.add(ident)
            y=read(open_pin(z['proof']))
            if r['mode']=='chain':
                assert y['origin']==s['ref'] and y['tag']=='rp6/'+name and y['index']==k
                assert y['before']==sig(q['ov_pre'])
                m=continuous(y)
                assert z['win']==y['win'] and z['first']==m[0]['won']
                rows.append(dict(k=k,proof=z['proof']['sha256'],**detail(name,key,m)))
                counts.update(chains=1,actual_fights=len(m),chain_wins=z['win'])
            else:
                t=y['label']
                assert t['tag']=='rp6/'+name and t['k']==k and t['seed']==seed
                query,actor=request(q['ov_pre'],q,seed,tape,t['enemy'],k,t['tag'],DEFAULT)
                assert y['proof']['query']==query and actor==t['actor']
                w,c=result_check(y['proof'],y['offers'],actor,q['ov_pre'])
                assert w['won']==z['win'] and w['z']==z['z'] and c==t['profile']
                counts.update(singles=1,single_wins=z['win'])
    dump('native_'+name+'.csv',rows)
    print(name,counts,flush=True)
    return dict(counts=counts,phase=pin(path))

def check(mode):
    stages=('case16','case48') if mode=='cases' else ('hold4','hold16','hold48')
    groups={t:check_group(t) for t in stages}
    if mode=='cases':
        root=JOB/'transfer'
        total=Counter()
        for ref in read(root/'complete.json')['records']:
            t=read(open_pin(ref))
            m=actual(t['full'])
            assert sig(m)==sig([r['mark'] for r in t['summary']['bouts']])
            total.update(real=1,first=int(bool(m and m[0]['won'])))
        for ref in read(root/'sensitivity.json.gz')['records']:
            m=continuous(read(open_pin(ref)))
            total.update(transfer_chains=1,transfer_fights=len(m))
        groups['transfer']=dict(counts=total)
    print(put5(JOB/f'audit/native-{mode}.json.gz',groups))

if __name__=='__main__':
    check(sys.argv[1])
