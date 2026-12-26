"""Matched comparisons before the opening five cards have been dealt."""
from panel5 import *
def ablations():
    for enc in ['FUZZY_WURM_CRAWLER_WEAK',IDS[0],IDS[4],IDS[7],IDS[1]]:
        entries=[('base',dict(add=[])),('Puzzle',dict(add=[],relics=['CentennialPuzzle']))]
        for name in ['Breakthrough','FightMe','Uppercut']:
            for addon in [[],['CentennialPuzzle','PaperPhrog','SparklingRouge']]:
                entries.append((name+('PlusKit'if addon else ''),dict(add=[[name,0]],relics=addon)))
        if enc!=IDS[1]:
            for name in ['BurningPact','FeelNoPainCard']:
                for u in [0,1]:entries.append((name+'+'*u,dict(add=[[name,u]])))
            entries.extend([('Both',dict(add=[['FeelNoPainCard',0],['BurningPact',0]])),('BothTrance',dict(add=[['FeelNoPainCard',0],['BurningPact',0],['BattleTrance',0]]))])
        yield enc,enc,entries
if __name__=='__main__':
    q=read(J/'diff/pa2.json')
    assert not q['bad']and not read(J/'generated/pa2.json')['bad']
    register('pa',q['backend'],ablations(),54000000,910000,16)
