from arsenalqa5 import *
from batch5 import wider,actual,snap
import math5
import compare5
BLADE=[29194,29202]
def catalog():
    # Level deltas come from versioned build_card_for_version into a controlled deck.
    p=Probe('g3')
    frames={}
    for up in [0,1]:
        cs=sorted(set(all_cards()+['InfernalBlade','ShrugItOff','Peck','Impervious','Bloodletting','Tremble']))
        ctrl=dict(enc=IDS[4],add=[[nm,up]for nm in cs],upgrade=list(range(10))if up else [])
        f=p(seed=seed(next(masters('development')),0,0),init=True,control=ctrl)[0]
        frames[up]={c['kind']:c for c in f['deck']}
    p.close()
    store('generated/levels.gz',dict(v0=frames[0],v1=frames[1]))
    print([(k,c['damage'],c['level'])for k,c in frames[1].items()if k in ['Peck','Cinder','FightMe','SwordBoomerang','TwinStrike','InfernalBlade']],now(),flush=True)
def blades(reps):
    seeds=iter(itertools.islice(masters('development'),170,5100))
    for j in range(reps):
        for k in BLADE:yield f'real.{k}',prefix(k)
        for enc in [IDS[4],IDS[7],IDS[8],'FUZZY_WURM_CRAWLER_WEAK']:
            for cards in [['TwinStrike','Peck'],['Bludgeon','ShrugItOff'],['PommelStrike','IronWave','Bash'],['SwordBoomerang','Cinder'],['InfernalBlade','Cinder']]:
                ctrl=dict(enc=enc,add=[[c,0]for c in cards],relics=['RazorTooth'])
                yield cards[0],dict(seed=seed(next(seeds),0,0),init=True,control=ctrl)
def actual_limited(ver,tag):
    assert not read(J/f'diff/{tag}.json')['bad']
    actual(ver,'dev',BLADE,tag,wider)
    for k in BLADE:series(ver,tag,k,real(k),range(1,5),7500000,325000)
if __name__=='__main__':
    if sys.argv[1]=='catalog':catalog()
    if sys.argv[1]=='test':exercise(sys.argv[2],sys.argv[3],itertools.chain(blades(int(sys.argv[4])),regA(2)))
    if sys.argv[1]=='policy':actual_limited(sys.argv[2],sys.argv[3])
