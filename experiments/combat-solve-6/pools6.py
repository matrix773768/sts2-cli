from scope6 import *
from pilot6 import extract
import math
def make():
    locked();cat,hashes=extract()
    assert hashes==read(Z/'pre.json')['source']
    rows=[]
    nested={'InfernalBlade':'red.attack','Stoke':'red.all','Discovery':'red.all','Splash':'other.attack','JackOfAllTrades':'white.others','Jackpot':'red.zero','CalamityCard':'red.attack','Anger':'copy'}
    pending={'Havoc','Armaments','Cascade','SecretTechnique','SecretWeapon','SeekerStrike','Purity','ThinkingAhead','Catastrophe','BeatDown','Splash','Discovery','Headbutt','Cinder','Brand','BurningPact','TrueGrit','StampedeCard','MayhemCard','HellraiserCard'}
    hooks={'Unmovable','JuggernautCard','BarricadeCard','TheBombCard','ThrummingHatchet','PanicButton'}
    for source,n in [(BL,33),(BL+'+',33),(ATT,33),('SkillPotion',27),('PowerPotion',18),('ColorlessPotion',51)]:
        direct=source.startswith(BL);done=direct or source==ATT
        kind='Attack'if done else source[:-6]
        pool=[r for r in cat if ('Colorless'if r[0]=='white'else r[1])==kind]
        assert len(pool)==n
        for i,(_,family,k,cost,hit,block,target)in enumerate(pool,1):
            ident=math5.KINDS.index(k)if k in math5.KINDS else -1
            flags=[]
            if not done:flags+=['bind']
            if k in nested:flags+=['copy'if k=='Anger'else 'generate','capacity'if k!='Anger'else 'stack']
            if k in pending:flags+=['pending']
            if k in hooks or family=='Power':flags+=['hook']
            if ident<0:flags+=['primitive']
            if not done and ident>=0 and ident not in DIRECT:flags+=['non_direct']
            if not done and ident<0 and not set(flags)&{'hook','pending','generate'}:flags+=['unresolved']
            if done:
                assert catalog()[k][:2]==(ident,0)
                primary='ready'
            elif 'generate'in flags:primary='generate'
            elif 'pending'in flags and ident not in DIRECT:primary='pending'
            elif 'hook'in flags and ident not in DIRECT:primary='hook'
            elif ident<0:primary='primitive'
            elif ident not in DIRECT:primary='unresolved'
            else:primary='bind'
            rows.append(dict(source=source,ticket=i,kind=k,family=family,cost=cost,hit=hit,block=block,target=target,level=0,
                n=n,den=n if direct else math.perm(n,3),skip=int(not direct),code=ident,primary=primary,tags='|'.join(flags),depends=nested.get(k,'')))
        print(source,Counter(z['primary']for z in rows if z['source']==source))
    csv5(D/'POOLS.csv',rows)
if __name__=='__main__':make()
