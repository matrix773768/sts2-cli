from walk8 import *
import risk7
def action(f,name):
    for i,d in enumerate(f['detail']):
        if d.startswith('PlayCard')and f['board']['hand'][int(re.search(r'\d+',d).group())]['kind']==name:return i
def test():
    preflight();p=Probe('g3');cases=[]
    try:
        for c in ['Havoc','Cascade','DistilledChaos']:
            seen=0
            for sd in risk7.domain('diagnostic')[:400]:
                q=risk7.case(sd,'MAWLER_NORMAL',['Headbutt','Headbutt']+([]if c=='DistilledChaos'else [c+'+']))
                q['control']['potions']=['DistilledChaos']if c=='DistilledChaos'else []
                f,=p(**q);tape=[];frames=[f]
                if c!='DistilledChaos'and action(f,c)is None:continue
                for _ in range(2):
                    a=next((action(f,v)for v in ('DefendIronclad','StrikeIronclad')if action(f,v)is not None),None)
                    if a is None:break
                    tape.append(a);f,=p(actions=[a]);frames.append(f)
                if len(tape)<2:continue
                a=action(f,c)if c!='DistilledChaos'else next(i for i,d in enumerate(f['detail'])if d.startswith('DrinkPotion'))
                if a is None:continue
                tape.append(a);f,=p(actions=[a]);frames.append(f);b=f['board']
                if not b['choice']:continue
                print(c,b['choice']['kind'],[v['kind']for v in b['play']],[v['kind']for v in b['discard']],[v['kind']for v in b['exhaust']],sum(n for v,n in b['bag']),b['energy'])
                for _ in range(3):
                    tape.append(0);f,=p(actions=[0]);frames.append(f)
                    if not f['board']['choice']:break
                b=f['board'];print('resumed',[v['kind']for v in b['discard']],[v['kind']for v in b['exhaust']],[v['kind']for v in b['top']])
                cases.append(dict(card=c,request=q,tape=tape,frames=frames));seen+=1
                if seen==3:break
            print(c,seen)
    finally:p.close()
    save('auto8.gz',cases)
if __name__=='__main__':test()
