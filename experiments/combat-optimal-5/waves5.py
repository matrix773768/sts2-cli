"""Paired opening distributions. Independent of timing and main nomination."""
from panel5 import *
def content():
    yield 'Base',dict(add=[])
    for k in [44,45,46,47,48,49,50,51,54,56]:
        for level in [0,1]:
            yield KINDS[k]+'+'*level,dict(add=[[KINDS[k],level]])
    yield 'PoorSleep',dict(add=[['PoorSleep',0]])
    for item in ['Clarity','CureAll','SoldiersStew','ShipInABottle','DropletOfPrecognition','RadiantTincture','Duplicator']:
        yield item,dict(add=[],potions=[item])
    for item in ['Pendulum','HappyFlower','RippleBasin','Vambrace','HornCleat','Gorget','SparklingRouge','Vajra']:
        yield item,dict(add=[],relics=[item])
    for label,items in [('Cinder-Ash',['Cinder','AshenStrike']),('Cinder-Double',['Cinder']),('Stampede-Anger',['StampedeCard','Anger']),('Stampede-Pommel',['StampedeCard','PommelStrike']),('Rage-Dagger',['RageCard','DaggerThrow']),('Spite-Mantle',['Spite','CrimsonMantle']),('Expect-Bludgeon',['ExpectAFight','Bludgeon']),('Expect-Stampede',['ExpectAFight','StampedeCard']),('Spite-Hemo',['Spite','Hemokinesis']),('Edge',['Unrelenting','Bludgeon'])]:
        yield label,dict(add=[[k,0]for k in items],potions=['Duplicator']if label=='Cinder-Double'else [])
def groups3():
    for group,enc in [('solo','FUZZY_WURM_CRAWLER_WEAK'),('draw','FUZZY_WURM_CRAWLER_WEAK'),('pair',IDS[7])]:
        entries=[]
        for label,c in content():
            if group=='draw':
                if label in ['Duplicator','Cinder-Double']:continue
                c['add'].append(['ShrugItOff',0])
            entries.append((label,c))
        if group=='pair':
            for card in ['Cinder','Anger','StampedeCard','TwinStrike']:
                entries.append(('Horn-'+card,dict(add=[[card,0]],relics=['GremlinHorn'])))
        yield group,enc,entries
    for i in [2,3,12,15,8,11]:
        yield IDS[i],IDS[i],[(key,dict(add=[]if key=='Base'else [[key,0]]))for key in ['Base','IronWave','PommelStrike','Peck','TwinStrike','Dismantle']]
if __name__=='__main__':
    if sys.argv[1]=='plan':
        for run in ['e14a','e15a','e16a','e17a','e18a','e19b']:assert not read(J/f'diff/{run}.json')['bad']
        register('r3','m21b',groups3(),95000000,885000,18)
    else:distribute('r3',int(sys.argv[1]),int(sys.argv[2]))
