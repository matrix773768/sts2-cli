"""Cuts on mechanism dependencies. Only the approved DEV opening projection goes in."""
from transfer3s import *
def combo(f,ir):
    z,c,used=adapt(f,ir,CHECK)
    if not set(used)&set(CHECK):return z,c,used
    z=set(z);b=f['board'];foe=math5.FOES.get(math5.ids(b))
    k=Counter(t['kind']for t in f['deck']);rel=set(dict(b['relics']))
    if 'FightMe'in k and foe not in {107,101,4,7,100,0,105,106,124}:z.add('foe-strength')
    if 'ExpectAFight'in k:
        if set(k)&{'Anger','Stomp','Unrelenting','StampedeCard'}or 'StrikeDummy'in rel or 'LiquidMemories'in b['potions']:z.add('discount')
    if 'StampedeCard'in k:
        if k['StampedeCard']!=1 or foe not in BASIC|{106,107,112,124,125,126}:z.add('auto-end')
        if any(t['kind']not in {'StrikeIronclad','Bash','Bludgeon','IronWave','PommelStrike','TwinStrike','PerfectedStrike','Anger','Rampage','SetupStrikeCard'}for t in f['deck']if t['card_type']=='Attack'):z.add('auto-play')
        if 'LiquidMemories'in b['potions']or rel&{'OrnamentalFan','LetterOpener'}:z.add('auto-listen')
    return sorted(z),c,used
def census():
    rows=root();u=U3('prod')
    assert fixed()==read(Z3s/'plan.json')['extractor']
    out=[]
    try:
        for (part,j,x),r in zip(openings(),rows,strict=True):
            f=x['f'];assert r['entry']==x['r']['entry_key']and sha(raw(f))==r['public']
            z,ok,used=combo(f,u.ir)
            was=r['remaining']
            if not was:assert not z and not used
            hits=set(used)&set(CHECK);auto=set(used)-hits
            stage='denied'if z else 'base'if not was else 'joint'if hits and auto else 'existing'if hits else 'transfer'if auto&set(TRANSFER)else 'learn'
            mapped=[t for t in z if not t.startswith('joint.card.')]
            mapped=sorted(set(z)|{'joint.card.'+t for t in used})
            assert (not mapped)==(not was)
            if not z:
                g=Extended(f);audit_vars(f,g.init);check.compare(g,g.init,u,f)
                assert all(g.count[u.ir[t]['code']]for t in auto)
            out.append(dict(rank=r['rank'],stage=stage,gaps=z,bind=ok,used=used,map=mapped))
    finally:u.close()
    put3s('ledger.gz',out)
    for side in ('Weak','Normal'):
        items=[(r,d)for r,d in zip(rows,out)if r['room']==side]
        print(side,Counter(d['stage']for r,d in items),sum(d['bind'] for r,d in items))
        for part in ('build','probe'):
            print(part,Counter(tuple(d['used'])for r,d in items if r['part']==part and d['stage']not in ('denied','base')and not r['used']))
if __name__=='__main__':census()
