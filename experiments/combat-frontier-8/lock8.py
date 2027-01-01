from lab8 import *
import wire8 as w
def f4(r,pin,samples=0,**kwargs):
    pool=(w.Card(1,6),w.Card(1,0,5),w.Card(2,0,30),w.Card(2,8,expose=2))
    b=w.pack([0]*int(r['s'])+[1]*int(r['d'])+[2]*int(r['k'])+[3]*pin)
    return w.line(pool,[(int(r[i]),0,0,0,0)for i in ['x','y']],(int(r['hp'])-21,0),b,b,v=(pin,0),top=(3,)*pin,tail=0,fixed=0,samples=samples,**kwargs)
def test():
    guard()
    import price8 as p
    rows0=rows(D/'P1.csv')
    for x in rows0:
        old,=[v for v in rows(REF)if v['a']==x['a']and v['hp']==x['hp']and v['method']=='D21']
        assert old['cost']==x['cost']and old['n']==x['states']
    assert digest(A/'duo2.exe')==get(R/'docs/combat-frontier-2/LOCK-SEA.json')['sha256']['combat-frontier-2/duo2.exe']
    raw=subprocess.check_output([A/'duo2.exe','flow','8','3','39.47','24','13','0','D21']).decode().strip()
    assert abs(float(raw.split(',')[4])-float(F(rows0[0]['cost'])))<1e-9
    hands=R/'docs/combat-frontier-7/HAND.csv'
    data=[]
    for i in [268,274]:
        r=rows(hands)[i]
        vals=[]
        for top,key in [(1,'pin'),(0,'plain')]:
            v=subprocess.check_output([W/'bin/proto.exe'],input=f4(r,top).encode()).decode().split()
            assert v[0]=='V' and v[2]=='false' and abs(8+float(v[1])-float(r[key]))<1e-9
            vals.append(8+float(v[1]))
        data.append(vals)
    trips=[]
    for f in sorted((W/'cal1').glob('*/*.gz')):
        saved=get(f);u=saved['doc']['result']['world']
        v=get(Y/'bench'/f.parent.name/f.name)['result']['world']
        assert (u['tape'],u['settled'])==(v['tape'],v['settled'])
        trips.append([f.parent.name,f.stem,len(u['search_log']),len(u['tape']),saved['sha']])
    assert len(trips)==8
    proof=get(W/'checks/cal1.json')
    assert proof['window']==data and proof['rep']==trips and proof['old'].split(',')[:-2]==raw.split(',')[:-2]
    policy=dict(engine='proto',exact='all 252 D21, 21 ordered builds, no score truncation. Independent OP4 Fraction forward replay. Ordered lexical action ids after 1e-9 total, remaining HP, paid.',
        targets='mean change <=1/20 and worst build change <=1/5. Extra <=1/10 and worst <=3/10.',
        cuts='same 8 x 12. D20 D10 D00 F00 vs full, K21 on all. No filtering.',
        pins='F3 decks 11124/5,11135/6 x 33 42 51 x z 1..3, full vs shared, regret <=0.08. F4 all 288 including ties vs exact, low budget 3 strata. Different later demand using same initial moves, exact controls before withheld test.',
        native='public stock input parity before reducing precision. Additional gates remain separate.',
        split='see BASE. Pilot 4 first pairs and F4 two examples used for checks, all retained for ability regression.')
    files=[E/k for k in ['lock8.py','wire8.py','build8.py','price8.py','native8.py']]+list(E.glob('*.rs'))
    assert all(digest(E/k)==h for k,h in get(W/'bin/proto.json')['src'].items())
    pin('M_LOCK',policy,files+[W/'bin/proto.exe',REF,W/'checks/cal1.json',hands,D/'BASE.json',D/'P1.csv',
            Path(p.op.__file__),E.parent/'combat-frontier-3/exact3.py',E.parent/'combat-frontier-4/audit_math.py'])
    print('ready',guard(),data,digest(D/'M_LOCK.json'))
if __name__=='__main__':test()
