"""One matched public pre-deal series for each elite and loadout, two masters."""
from panel5 import *
from eliteqa5 import ELITES
def encounters():
    for seed_group in [0,1]:
        for enc in ELITES:
            controls=[('base',[]),('Bash+',[])]
            for name in ['Peck','ShrugItOff','Inflame','PommelStrike','TwinStrike','IronWave','Uppercut','Bludgeon']:
                controls.append((name,[[name,0]]))
            controls.extend([('Vulnerable',[['Bully',1],['Tremble',1]]),('Tempo',[['SetupStrikeCard',1],['TwinStrike',1]]),('Wave',[['IronWave',1],['ShrugItOff',1]]),('Power',[['Inflame',1],['Peck',1]])])
            yield enc+str(seed_group),enc,[(nm,dict(add=add,upgrade=[9]if nm=='Bash+'else [],elite=True))for nm,add in controls]
if __name__=='__main__':
    if sys.argv[1]=='plan':
        q=read(J/'diff/elite1.json')
        assert q['backend']=='m12'and not q['bad']
        register('el','m12',encounters(),85000000,980000,20)
    else:distribute('el',int(sys.argv[1]),int(sys.argv[2]))
