"""Controlled extension. Public HP/phase/start distribution, not an acceptance panel."""
from panel5 import *
from harborqa5 import HARBOR,GARDENS
def dock():
    for enc in HARBOR+[IDS[0],IDS[7]]:
        elite=enc==GARDENS
        entries=[('base',dict(add=[],elite=elite)),('Bash+',dict(add=[],upgrade=[9],elite=elite))]
        for card in ['Whirlwind','ViciousCard','Bludgeon','ShrugItOff','TwinStrike','IronWave','Uppercut','Inflame']:
            for lv in [0,1]if card in ('Whirlwind','ViciousCard','Bludgeon')else [0]:
                entries.append((card+'+'*lv,dict(add=[[card,lv]],elite=elite)))
        entries.append(('PowerWind',dict(add=[['Inflame',1],['Whirlwind',1]],elite=elite)))
        entries.append(('Guard',dict(add=[['IronWave',1],['ShrugItOff',1]],elite=elite)))
        yield enc,enc,entries
if __name__=='__main__':
    if sys.argv[1]=='plan':
        q=read(J/f'diff/{sys.argv[3]}.json')
        assert not q['bad']
        register(sys.argv[2],q['backend'],dock(),64000000,1100000,16)
    else:distribute(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]))
