"""Block carry, card-gain history, and retaliation. Matched draws and upgrades."""
from panel5 import *
def arrays():
    for i in ['FUZZY_WURM_CRAWLER_WEAK',IDS[0],IDS[4],IDS[7]]:
        for r in [0,1]:
            cards=[['ShrugItOff',0]]if r else []
            entries=[('Base',dict(add=cards))]
            for c in ['BarricadeCard','Unmovable','JuggernautCard']:
                if c=='JuggernautCard'and i==IDS[7]:continue
                for j in [0,1]:entries.append((c+'+'*j,dict(add=cards+[[c,j]])))
            yield i+('-draw'if r else '-solo'),i,entries
if __name__=='__main__':
    q=read(J/f'diff/{sys.argv[1]}.json')
    assert not q['bad']
    register('guard',q['backend'],arrays(),32000000,580000,14)
