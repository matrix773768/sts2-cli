"""Single fight / single decision / fixed prefix / compatible worlds / cold audit CLI.
A diagnostic root is replayed to the natural end, never spliced back into acceptance.
"""
from hub5 import *
from contrast_f5 import first,group,decisions
import argparse
def inputs(name):
    return get((HOST if (HOST/(name+'.gz')).exists()else ASSETS)/(name+'.gz'))
def find(inputs_name,key):
    return next((r,b)for r,b in inputs(inputs_name)if r['id']==key)
def explain(item,step):
    x=item['result'];l=next(l for l in x['world']['search_log']if l['step']==step)
    admit=l.get('chosen',l.get('chance_override'))
    d=group(item)[step]
    out=[]
    for i,o in enumerate(l['options']):
        status='selected'if i==admit else 'unpriced singleton'if 'scores'not in l else 'conditional hold'if not l['has_reference']and admit is None else 'replaced by D'if l.get('por_replaced')==i else 'H/F'if l.get('co',{}).get('local',[None])[0] in (i,i+l['count']) else 'score/order'
        out.append(dict(route=o['actions'],end=o['end'],i=i,quote=l['scores'][i]if 'scores'in l else None,
            eligible=not o['end'].get('terminal')or o['end']['hp']>0,note=status))
    return dict(menu=out,commit=l['f5']['commit'],conditional=d,log=l)
def cli(a):
    assert a.out.isidentifier()
    if a.action=='cold':
        from audit_f5 import audit
        setup()
        with closing(pv.Verify())as p:
            z=get(ARCH/a.source/(a.id+'.gz'))
            report=audit(p,z)
            delta=first(get(ARCH/a.compare/(a.id+'.gz')),z)if a.compare else None
            record(W/a.out/'audit.gz',dict(report=report,difference=delta))
            print('FULL',a.id,report['native']['settled'],'first difference',delta)
        return
    from host5 import Host
    r,b=find(a.inputs,a.id)
    with closing(Host(a.tag))as h:
        def play(label,mode,forced=None,key=None,detail=False):
            stub={}if forced is None else dict(audit_force=forced)
            if key is not None:stub.update(resalt_at=len(forced),resalt_key=key)
            t=h.fight(b,mode,detail,stub)
            w=t['world']
            assert forced is None or w['tape'][:len(forced)]==forced
            z=dict(result=t,b=b,case=r,offline=stub)
            record(W/a.out/(label+'.gz'),z)
            print(label,a.id,w['status'],w['settled'][0]['hp'],len(w['search_log']),flush=True)
            return z
        item=play('autonomous',a.reserve)
        if a.action=='fight':pass
        elif a.action=='worlds':
            for k in (554721,1981003):
                play('world'+str(k),a.reserve,[],k)
        else:
            at=a.step
            target=next(l for l in item['result']['world']['search_log']if l['step']==at)
            prefix=item['result']['world']['tape'][:at]
            if a.action=='root':
                again=play('restore',a.reserve,prefix,detail=True)
                old=next(l for l in decisions(item)if l['step']==at)
                new=next(decisions(again))
                assert old==new
                x=explain(again,at)
                record(W/a.out/'explain.gz',x)
                print('step',at,'size',len(x['menu']),'commit',x['commit'],'expanded',x['log']['stats']['steps'])
            if a.action=='force':
                # Only a verified open route or the trigger of a barrier. No guessed suffix.
                word=list(map(int,a.word.split(',')))
                certified=[o['actions']for o in target['options']]
                certified.extend(row['prefix']+[row['reveal_action']]for row in target['prefixes']if 'event'in row)
                assert word and word in certified
                renewed=play('fixed',a.resume,prefix+word)
                after=renewed['result']['world']['search_log']
                assert not after or after[0]['step']==at+len(word)
        record(HOST/(a.out+'.json'),h.identity())
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['fight','root','force','worlds','cold'])
    p.add_argument('id')
    p.add_argument('out')
    p.add_argument('--tag',default='run2')
    p.add_argument('--reserve',type=int,default=0,choices=[0,1,2])
    p.add_argument('--resume',type=int,default=0,choices=[0,1])
    p.add_argument('--step',type=int,default=0)
    p.add_argument('--word')
    p.add_argument('--inputs',default='debug')
    p.add_argument('--source',default='bench1/c')
    p.add_argument('--compare',default='bench1/r')
    cli(p.parse_args())
