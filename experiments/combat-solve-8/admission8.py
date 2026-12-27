"""Release addendum. Preserve the sealed test order and the original denominator.
The additional predicate uses only the initial public construction."""
from scope8 import *
from collections import Counter
from cohort8 import verify

def retort_risk(f):
    b=f['board'];k={c['kind']for c in f['deck']}
    hit=('PowerPotion'in b['potions']or'JuggernautCard'in k)
    return hit and len(b['enemies'])>1,'ShrugItOff'in k

def additional(f):
    retort,draw=retort_risk(f)
    blocks=['retort.simultaneous_draw'] if retort and draw else []
    k={x['kind']for x in f['deck']}
    if 'BowSmack'in k and k&{'HeavyShot','HobblingShot','BlossomShot','RainShot'}:blocks.append('bow.impaled_energy')
    return blocks

def final_admit8(r,f,base,u):
    why=additional(f)
    if why:return sorted(set(gate_public(r,f,base)+why)),None
    return admit8(r,f,base,u)

def publish():
    preflight();bind8();c=verify()
    with (D/'SCOPE.csv').open(encoding='utf8')as f:rawrows=list(csv.DictReader(f))
    rules=[];issues=[];data=[];shots=[]
    for (r,f),line in zip(frames(),rawrows,strict=True):
        assert r['rank']==line['rank']and r['room']==line['room']
        risks=additional(f);retort,draw=retort_risk(f)
        if not int(line['menu']):continue
        if retort or draw and ('PowerPotion'in f['board']['potions']or any(g['kind']=='JuggernautCard' for g in f['deck'])):
            rules.append(dict(rank=r['rank'],area=r['enc'],source=line['source'],j=line['j'],old=line['s7'],
                         targets=line['lanes'],via_potion=int('PowerPotion'in f['board']['potions']),
                         via_deck=int(any(x['kind']=='JuggernautCard'for x in f['deck'])),with_draw=int(draw),
                         reason='|'.join(risks),record=line['state']))
        k={x['kind']for x in f['deck']}
        if 'BowSmack'in k:
            shots.append(dict(rank=r['rank'],area=r['enc'],source=line['source'],j=line['j'],old=line['s7'],
                          shooters='|'.join(sorted(k&{'HeavyShot','HobblingShot','BlossomShot','RainShot'})),
                          reason='|'.join(risks),record=line['state']))
        if risks:
            issues.append(dict(rank=r['rank'],source=line['source'],j=int(line['j']),room=r['room'],area=r['enc'],
                              issues=risks,old=int(line['s7']),pre=line['state']))
            continue
        assert line['state']=='ok'and int(line['done'])and int(line['quoted']),line['rank']
        data.append(line)
    assert len(rules)==11 and len(shots)==8 and len(issues)==3
    assert {t['rank']:t['pre']for t in issues}=={'5786':'error','24978':'error','24986':'ok'}
    assert all(not t['old'] and t['source']=='balance'for t in issues)
    checks=read(D/'CHECK.json')
    out=dict(task='combat-solve-8',binary=read(D/'LOCK.json')['solver']['binary'],tag=c['tag'],arm=c['arm'],
             lock=hashfile(Z/'freeze.json'),data=hashfile(D/'SCOPE.csv'),scan=c['input_sha'][f"scan/{c['scan']}.gz"],
             api=hashfile(H/'release8.py'),addendum=hashfile(H/'admission8.py'),withdrawals=issues,pre=checks['total'],
             rule='Authorized locked panel only. Require menu and no additional condition, use final_admit8.',
             grade='DEV_ONLY. No substitutions or promotions. Actual paths and their audits give lower bounds.',final={})
    census=read(Z/'census.gz');mapping={k['rank']:k for k in census}
    for room in ('Normal','Weak','All'):
        selected=[t for t in data if room in ('All',t['room'])]
        donors=lambda k:len({r['donor'] for r in selected if int(r[k])})
        st=dict(panel=checks['total'][room]['board'],s7=sum(int(v['s7'])for v in selected),
                static=len(selected),menu=len(selected),gains=sum(not int(r['s7'])for r in selected),
                donors=donors('menu'),areas=len({r['area']for r in selected}),targets=dict(Counter(r['lanes']for r in selected)),
                decks=len({tuple(sorted(mapping[v['rank']]['deck']))for v in selected}),
                withdrawn=sum(room in ('All',r['room'])for r in issues),rejected=checks['total'][room]['refused'])
        for key,field in [('quoted','quoted'),('complete','done'),('practical','fast')]:
            st[key]=sum(int(r[field])for r in selected);st[key+'_donors']=donors(field)
        assert st['static']+st['withdrawn']+st['rejected']==st['panel']
        assert st['s7']==checks['total'][room]['previous']
        out['final'][room]=st;print(room,st)
    csv8(D/'RETORT.csv',rules);csv8(D/'BOW.csv',shots)
    save(D/'DOMAIN.json',out)
if __name__=='__main__':publish()
