"""Observe public selection records and their lifetime in native controls."""
from scope8 import *
import risk7
def probe():
    preflight()
    p=Probe('g3');logs={}
    try:
        for name in ('GamblersBrew','GamblingChip','TouchOfInsanity','GigantificationPotion','BeetleJuice','VexingPuzzlebox','UnsettlingLamp','SneckoOil'):
            q=risk7.case(risk7.domain('diagnostic')[4],'MAWLER_NORMAL',['Anger','Whirlwind'])
            relic=name in ('GamblingChip','VexingPuzzlebox','UnsettlingLamp')
            q['control'].update(relics=[name]if relic else [],potions=[]if relic else [name])
            f,=p(**q);log=[f]
            if not relic:
                idx=next(i for i,d in enumerate(f['detail'])if 'DrinkPotion'in d)
                f,=p(actions=[idx]);log.append(f)
            b=f['board']
            c=b['choice']or{}
            print(name,b['phase'],b['energy'],b['powers'],b['enemies'][0]['powers'],[v['kind']for v in b['hand']],[(v['kind'],v['cost_modifiers'])for v in math5.keys(b) if v['cost_modifiers']],{k:v for k,v in c.items()if k!='options'})
            for j in range(3):
                if not b['choice']:break
                f,=p(actions=[0]);log.append(f);b=f['board']
                print('click',f['detail'][:1],(b['choice']or{}).get('picked'),[(v['kind'],v['cost_modifiers'],v['cost'])for v in b['hand']if v['cost_modifiers']])
            logs[name]=dict(q=q,log=log)
    finally:p.close()
    save('selection.gz',logs)
if __name__=='__main__':probe()
