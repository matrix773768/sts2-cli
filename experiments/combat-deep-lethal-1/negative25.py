"""Small finite support tests. Native combat is separately exercised by the regression jobs."""
from reverse25 import *
from itertools import product
def solve(support,action):
    leaves=[]
    for damage,num in support:
        cost=action(damage);leaves.append((cost,num))
    return sum(d*n for d,n in leaves)/sum(n for d,n in leaves)
def check():
    assert fixtures()
    worlds=[0,1];rules=[(x,y)for x,y in product(worlds,repeat=2)]
    success=lambda obs:max(sum(a==b for a,b in zip(policy,worlds))/2 for policy in rules if hidden(obs,policy))
    assert success([0,0])==.5 and success([0,1])==1
    assert not hidden(['public','public'],[0,1])
    # Known 12 next vs known 6. Taking 8 now must not kill the player.
    def choices(d,life,loss=30):
        curves=[[(d,1)],[(d,1)]]
        scores=[solve(h,lambda x:100 if i*8>=life else 8*i+loss*int(x+6*(i+1)<18))for i,h in enumerate(curves)]
        return scores.index(min(scores))
    assert choices(12,9)==0 and choices(6,9)==1 and choices(6,8)==0
    assert choices(12-6,9)!=choices(12,9)
    # Projection must not be used as an exact key across adverse effects.
    def card(d):return dict(kind='Strike',damage=d,level=0,card_type='Attack'if d else 'Skill',cost=1)
    attack=card(6);skill=card(0)
    header=dict(bag=[[attack,2],[skill,4]],top=[],bottom=[],powers=[],hand=[],discard=[])
    assert distribution(header)[1]==[(6,2),(12,4)]
    assert distribution(dict(header,bag=[[attack,1],[skill,4]]))[1]==[(6,1)]
    assert distribution(dict(header,bag=[[attack,2],[skill,3]]))[1]==[(12,1)]
    assert distribution(dict(header,top=[attack]*5))[1]==[(18,1)]
    assert distribution(dict(header,powers=[['Strength',2]]))[1]==[(8,2),(16,4)]
    assert distribution(dict(header,bag=[],discard=[attack,skill]))[0]=='shuffle proxy'
    assert now_damage(dict(header,energy=1,hand=[attack,attack]))==6
    assert now_damage(dict(header,energy=1,hand=[attack,dict(attack,cost=0)]))==12
    # Same scalar HP cannot imply monotonic outcomes with variable reactions.
    def projected_cost(left,asleep,threshold,expired,hit_count):
        # Controlled adversarial fixture, not a particular game's damage formula.
        upcoming=6 if expired else 9
        incoming=10*int(asleep and hit_count>0)+8*int(left<=threshold)
        return incoming+20*int(left>upcoming)
    assert projected_cost(7,False,7,False,0)>projected_cost(8,False,7,False,0)
    assert projected_cost(7,True,0,False,1)>projected_cost(7,True,0,False,0)
    assert projected_cost(9,False,0,True,0)>projected_cost(9,False,0,False,0)
    print('finite-support checks passed, including a deliberately infeasible two-world policy')
if __name__=='__main__':check()
