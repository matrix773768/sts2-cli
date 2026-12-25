"""Cold join of step-level CP action and damage logs with distinct per-arm proposed, admitted and selected paths."""
from nbase import *
import csv,io,re
def csvtext(rows):
    x=io.StringIO();w=csv.DictWriter(x,fieldnames=list(rows[0]),lineterminator='\n')
    w.writeheader();w.writerows(rows)
    return x.getvalue()
def recheck():
    d=T/'echo/h2';ticket=read(d/'done.json');assert fh(d/'events.log')==ticket['log']
    log=(d/'events.log').read_bytes()
    labels=['STOMP','SWORD_BOOMERANG','TWIN_STRIKE','MOLTEN_FIST','THRUMMING_HATCHET']
    cards=['Stomp','SwordBoomerang','TwinStrike','MoltenFist','ThrummingHatchet']
    actions=[];out={};hits=[]
    for spec in csv.DictReader((D/'handoff/HUNTER.csv').open(encoding='utf-8-sig')):
        name=spec['order'];p=T/f'hunter/h1/{name}.gz'
        assert fh(p)==read(p.parent/'done.json')['rows'][name]['file']
        a=read(p);w=a['world'];assert a['verification']=='FULL' and a['verified']
        s,t=ticket['rows'][name]['span'];assert ticket['rows'][name]['sha']==sig(a['proof']['trace'])
        text=log[s:t].decode()
        lines=text[text.rfind('CardDrawnEntry: Rd 2 (Player turn):'):].splitlines()
        current=None;parts=[]
        for line in lines:
            if 'CardPlayStartedEntry:' in line:
                card=line.split('started playing ')[1].split()[0].rstrip('.')
                parts.append((card,[]));current=card
            if 'DamageReceivedEntry:' in line:
                assert current==parts[-1][0]
                parts[-1][1].append(int(re.search(r'dealt (\d+) damage to HunterKiller',line)[1]))
            if 'CardPlayFinishedEntry:' in line:current=None
        assert len(parts)==4 and w['tape'][:4]==[3,0,0,1] and w['status']=='BattleVictory'
        f=w['settled'][0]
        assert len(w['tape'])==8 and f['hp']==64 and f['potions']==0
        hp=98;damage=0
        for j,(letter,(card,blows)) in enumerate(zip(name,parts,strict=True)):
            z=w['night'][j+4];b=z['board'];e=b['enemies'][0]
            code=w['tape'][j+4];played=z['legal'][code]
            index=int(re.search('hand_idx: ([0-9]+)',played)[1]);fact=b['hand'][index]
            assert fact['kind']==cards[ord(letter)-65] and labels[ord(letter)-65]==card
            assert b['hp']==58 and b['energy']==3-j and b['block']==0 and b['potions']==['BlockPotion']
            cost=fact['cost'];strength=dict(b['powers']).get('Strength',0);dex=dict(b['powers']).get('Dexterity',0)
            assert b['hand'][0]['cost']==3-j and cost==(1 if j<3 else 0) and strength==3-j and dex==-j
            assert dict(b['relics'])['PenNib']==(7+j)%10 and e['hp']==hp
            vul=dict(e['powers'])['Vulnerable']
            assert vul==1+int('D' in name[:j])
            per_hit=((fact['damage']+strength)*(2 if j==2 else 1)*3)//2
            assert blows==[per_hit]*({'B':3,'C':2}.get(letter,1))
            hp-=sum(blows);damage+=sum(blows)
            actions.append(dict(route=name,index=j+1,card=fact['kind'],action=code,hand_slot=index,
               energy=b['energy'],paid=cost,stomp=b['hand'][0]['cost'],strength=strength,dex=dex,nib=(7+j)%10,
               vulnerable=vul,block=b['block'],hp=b['hp'],foe=e['hp'],hits='+'.join(map(str,blows)),raw=sum(blows),
               remaining=max(0,hp),overkill=max(0,-hp),belt='BlockPotion',endHP=64 if j==3 else ''))
        assert hp<=0 and damage==int(spec['predicted_damage'])
        out[name]=dict(tape=w['tape'][4:],raw=damage,settled=f['hp'],hits=[v for _,v in parts],belt=f['potions'],file=fh(p))
    for arm in ['P','W','N','T','J']:
        p=T/f'hunter/h2/{arm}.gz'
        assert fh(p)==read(p.parent/'done.json')['rows'][arm]['file']
        a=read(p);w=a['world'];z=w['search_log'][0];f=w['settled'][0];plan=z['nplan']
        assert a['verified'] and a['verification']=='FULL' and f['hp']==64
        assert len(w['search_log'])==1 and z['step']==4
        if arm=='P':
            edges=plan['edges']
            for t,block,potions in [(13,12,[]),(102,0,['BlockPotion'])]:
                x=edges[t];assert x[5]==block and x[10]==potions and x[8][0][0]==53
            assert edges[164][8][0][0]-edges[165][8][0][0]==36
        for name,h in out.items():
            tape=h['tape']
            chosen=z.get('ntie',[None,z['chance_override']])[-1]
            view=[j for j,x in enumerate(z['options'])if x['actions']==tape]
            assert len(view)<=1
            if view:assert z['scores'][view[0]]==64 and z['options'][view[0]]['end']=={'terminal':True,'hp':64}
            times=[v[0]for v in plan['stops']if v[1]==tape and v[2]=='terminal']
            hit=dict(arm=arm,route=name,proposed=int(any(p[1]==tape for p in plan['paths'])),arrived=times[0] if times else '',
                    admitted=int(bool(view)),index=view[0] if view else '',selected=int(chosen in view),executed=int(w['tape'][4:]==tape),
                    hp=f['hp'],potions=f['potions'],score=z['scores'][view[0]]if view else '',readout=z['chance_override'],execute=chosen)
            assert hit['selected']==hit['executed']
            hits.append(hit)
    put(D/'HUNTER-STEPS.csv',csvtext(actions));put(D/'HUNTER-ONLINE.csv',csvtext(hits));put(d/'checked.json',out)
    print({k:h['hits'] for k,h in out.items()})
    print([(v['arm'],v['route']) for v in hits if v['selected']])
if __name__=='__main__':recheck()
