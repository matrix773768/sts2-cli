"""Only this OFFLINE replay imports the six hypotheses. No hand references in the online program."""
from nengine import *
def cp():
    sys.path.insert(0,str(E/'combat-trace-1'))
    import replay_trace as rt
    b,c,old,cv,h=rt.target('CP')
    assert [x['kind'] for x in cv['board']['hand']]==['Stomp','SwordBoomerang','TwinStrike','MoltenFist','ThrummingHatchet']
    assert cv['step']==4 and len(b['prefix'])==229
    return b,c['tx_force'],cv,h,old
def path(line):
    hand=list('ABCDE');x=[]
    for a in line:
        j=hand.index(a);x.append(j);hand.pop(j)
    return x
def strip(w):
    return [dict(step=x['step'],pre={k:x['board'][k] for k in ('hp','energy','block','powers','potions','enemies','relics','hand')},
                menu=x['legal'],taken=w['tape'][x['step']]) for x in w['night'] if x['step']>=4]
def cases():
    return {r['order']:int(r['predicted_damage']) for r in csv.DictReader((D/'handoff/HUNTER.csv').open(encoding='utf-8-sig'))}
def run(tag,build,*arms):
    folder=T/'hunter'/tag
    b,force,cv,h,old=cp()
    prepare(folder,build,dict(test='CP',source=h))
    boot(folder)
    rows={}
    if not arms:
        for line,pred in cases().items():
            checktime(900)
            target=force+path(line)
            r=battle(b,dict(P,tx_force=target,nframes=True))
            w=r['world'];f=w['settled'][0]
            a=save(folder,line,r)
            assert w['night'][4]==cv and w['tape'][:len(target)]==target
            frames=strip(w);used=[x[2] for x in f['actions'][4:]]
            print(line,f['win'],f['hp'],used,flush=True)
            assert all(x.startswith('PlayCard') for x in used[:4])
            for t,k in enumerate(line):assert frames[t]['pre']['hand'][path(line)[t]]['kind']==cv['board']['hand']['ABCDE'.index(k)]['kind']
            rows[line]=dict(expected=pred,file=a,tape=w['tape'],hp=f['hp'],win=f['win'],potion=f['potions'],steps=len(used))
    for arm in arms or ['P','W','S','N']:
        checktime(900)
        cap,mode={'P':(192,0),'W':(2816,0),'S':(192,1),'N':(192,2),'T':(192,2),'J':(2816,0)}.get(arm,(None,None))
        if cap is None:cap,mode=map(int,arm.split('m'))
        c=dict(P,cap=cap,tx_force=force,nframes=True,night=mode,ntie=arm in ('T','J'),ndetail=True)
        a=battle(b,c);w=a['world'];z=head(a);f=w['settled'][0]
        k=save(folder,arm,a)
        assert w['night'][4]==cv
        if arm in ('P','S'):assert w['tape']==old['world']['tape'] and f==old['world']['settled'][0]
        print(arm,len(z.get('options',[])),z['nplan']['scope'],w['tape'],f['hp'],f['potions'],flush=True)
        rows[arm]=dict(file=k,tape=w['tape'],hp=f['hp'],win=f['win'],potion=f['potions'])
    put(folder/'done.json',dict(rows=rows,source=h,frame=sig(cv),at=now()))
