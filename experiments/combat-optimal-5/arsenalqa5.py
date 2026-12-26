from hatchqa5 import *
import choose5
def all_cards():
    return sorted(choose5.static_cards('AttackPotion'))
def new_trials(n):
    more=[nm for nm in all_cards()if nm not in choose5.PICKS]
    seeds=iter(itertools.islice(masters('development'),1300,41000))
    for j in range(n):
        for nm in more:
            for enc in [IDS[0],IDS[7],IDS[17],'TOADPOLES_WEAK','FUZZY_WURM_CRAWLER_WEAK']:
                yield nm,dict(seed=seed(next(seeds),0,0),init=True,control=dict(enc=enc,add=[[nm,j%2]]))
def stress(name,n,g,s,v,k,a,rng):
    if name=='BodySlam' and n%5:
        for q in v:
            if 0<q<=64 and g.data[(q-1)//4][0]==1:return q
    if name=='Thrash'and n%3:
        for q in v:
            if 0<q<=64 and g.data[(q-1)//4][0]==75:return q
    return a
def regA(n):
    return itertools.chain(new_trials(n),worms(4),port_cases(4),ruby(3),regression20())
if __name__=='__main__':
    if sys.argv[1]=='diff':exercise(sys.argv[2],sys.argv[3],regA(int(sys.argv[4])),stress)
    if sys.argv[1]=='offers':
        choose5.PICKS=all_cards()
        choose5.test(sys.argv[2],sys.argv[3],int(sys.argv[4]))
