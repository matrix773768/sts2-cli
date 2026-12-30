"""Feed known engineering tapes to the relay. This test never runs a TREE decision."""
from playrun import *
def check():
    verify()
    import carrier8
    rows=[]
    with outer()as ss:
        for i in range(2):
            source=old.OUT/f'p2/dev/{i:04}.gz'
            original=read(source)['world']
            seed=old.get('registry.json')['worlds']['dev'][i]['seed']
            count=0
            def action(q):
                nonlocal count
                if q['prefix']is not None:
                    assert q['prefix']==original['tape'][:q['step']]
                    assert q['snapshot']==original['ov_fights'][count]
                    s=original['settled'][count]
                    assert q['hp']==s['entry'] and q['before']==s['before']
                    count+=1
                return original['tape'][q['step']]
            x=carrier8.run(ss,seed,action)
            assert x['valid']and x['world']==original and count==len(original['settled'])
            rows.append(dict(index=i,input=digest(source),tape=sha(raw(original['tape'])),steps=original['steps'],fights=count))
    info('relay',rows,save('relaycheck.json',dict(relay=digest(relay()),rows=rows)))
if __name__=='__main__':check()
