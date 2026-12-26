"""Three families: isolated effect plus upgrades, consumables, relic triggers."""
from differ5 import *
BATCH2=[19929,32329,23297]
BATCH3=[11361,19921,25273,27465,30170,15490,18658]
def extras(n):
    seq=iter(itertools.islice(masters('development'),1500,4800))
    def case(z):
        return dict(seed=seed(next(seq),0,0),init=True,control=z)
    for t in range(n):
        for c in range(26,32):
            for u in (0,1):
                i=[0,4,7,18,19][t%5]
                yield KINDS[c]+'.'+str(u),case(dict(enc=IDS[i],add=[[KINDS[c],u],['TwinStrike',0],['DefendIronclad',1]]))
        for pot in POTS[1:]:
            i=[0,4,7,18,19][t%5]
            yield pot,case(dict(enc=IDS[i],add=[['PerfectedStrike',0],['Dismantle',1]],potions=[pot]))
        for rel in ['BronzeScales','StrikeDummy','LetterOpener','Anchor','Akabeko','EmberTea']:
            yield rel,case(dict(enc=IDS[[0,4,7,18,19][t%5]],add=[['ShrugItOff',0],['BattleTrance',0],['IronWave',1]],relics=[rel]))
        for k in BATCH3:yield f'real.{k}',prefix(k)
if __name__=='__main__':exercise(sys.argv[1],sys.argv[2],itertools.chain(cases(11),extras(int(sys.argv[3]))))
