"""Cold trajectories. Replay each distinct complete tape, then bind each submission individually."""
from audit_f6 import *
def business(z):
    x=z['result'];w=x['world'];r=x['result']
    return stable([z['case'],z['b'],z['cfg'],w['search_log'],w['settled'],w['ov_end'],w['status'],w['tape'],
        w['audit_root_public'],w['por']['additional'],w['por']['cHead'],r['b_receipts'],r['c_receipts'],x['lanes']])
def stable(x):
    if type(x)==list:return list(map(stable,x))
    if type(x)==dict:return {k:stable(v)for k,v in x.items()if not k.endswith('_ns')and k not in
        ('price_sec','batch_seconds','native_profile','verified','proof','proposer')}
    return x
def run(name,tree=False):
    guard(True);setup()
    rows=[];count=Counter()
    with closing(pv.Verify())as p:
        for r,b in get(HOST/'locked.gz'):
            id=r['id'];used={}
            for mode in ('T'if tree else 'CANLW'):
                primary=get(W/'test'/mode/(id+'.gz'))
                assert primary['case']==r and primary['b']==b
                if tree:
                    x=primary['control'];e=verified(r,p.probe)
                    assert e['prefix']==b
                    replay={k:x[k]for k in ('tape','settled','won')}
                    p.independent(e,replay)
                    assert replay['proof']['boundary']==x['proof']['boundary']
                    assert replay['proof']['binding']['actions']==x['proof']['binding']['actions']
                    record(W/name/'T'/(id+'.gz'),replay)
                    count['tree']+=1
                    continue
                second=get(W/'cold'/mode/(id+'.gz'))
                a,y=business(primary),business(second)
                assert a==y,(id,mode,compare.delta(a,y))
                w=primary['result']['world'];path=tuple(w['tape'])
                if path not in used:
                    proof=prove(p,primary);used[path]=(mode,proof)
                    record(W/name/mode/(id+'.gz'),proof);count['tapes']+=1
                k,proof=used[path]
                u=proof['native'];assert u['proof']['binding']['status']=='verified'
                assert u['settled']==w['settled'][0]['hp'] and u['won']==w['settled'][0]['win']
                assert u['proof']['boundary']['end']==w['ov_end']
                assert proof['frames'][0]['detail']==w['audit_root_public']['menu']
                t=routecheck(primary,proof['frames'])
                assert routecheck(second,proof['frames'])==t
                rows.append(dict(id=id,mode=mode,file=k,stable=sig(a),roots=len(w['search_log']),moves=len(path),
                         submitted=t['changed'],compared=t['compared'],reveal=t['reveal'],missing=t['missing']))
                count['policies']+=1
            print(id,len(used),flush=True)
        record(HOST/(name+'.json'),dict(count=count,procs=p.c.lab.proc_events,completed=now()))
    if not tree:table('FULL',rows)
    print(count)
if __name__=='__main__':run(sys.argv[1],len(sys.argv)>2)
