"""Re-run the approved training-domain filters on fresh public Act I prefixes."""
from env5 import *
def enroll(tag,start,end):
    import acquire
    t=acquire.base()
    import gates8 as g
    v=get('native-registry.gz')['rows']
    guard();c=Counter();keep=[];probe=g.Probe('g3')
    g.check.project=g.wire6.OLD_PROJECT
    g.check.menu=g.wire6.OLD_MENU
    g.math5.POT_CODE.pop(g.ATT,None);g.math5.SINGLE.pop(28,None)
    u=g.fixed_s5.New('b1')
    try:
        for j in range(start,end):
            reg=v[j]
            assert reg['role']=='tune' or (OUT/'lock.json').exists() and reg['role']in ('review','transfer')
            path=OUT/f'arrival/arrive/{j}.gz'
            if not path.exists():c['no world']+=1;continue
            a=get(path);w=get(f'prefix/{j}.gz');i=reg['seed']
            assert a['seed']==i==w['seed']
            for k,(off,act,h,life,*_)in enumerate(a['fights']):
                if act!=1 or not h or h[1]not in ('Normal','Weak'):continue
                enc,room=h[:2];c[room]+=1
                f,=probe(seed=i,prefix=w['actions'][:off],init=True)
                b=f['board'];assert f['enc'][:2]==[enc,room]and b['hp']==life
                cards=[q['kind']for q in f['deck']];rel=sorted(dict(b['relics']))
                if any(q['enchantments'] and not g.wide1.sown(q)and (q['kind'],q['enchantments'])not in
                   [('DefendIronclad',[['Nimble',2]]),('StrikeIronclad',[['Spiral',1]])]for q in f['deck']):
                    c['enchantment']+=1;continue
                if 'ExpectAFight'in cards and ('PowerPotion'in b['potions']or'HellraiserCard'in cards):
                    c['isolation']+=1;continue
                if set(rel)&{'LizardTail','Wuppy','Pendulum','TuningFork','JossPaper','RedSkull'}:
                    c['memory']+=1;continue
                entry=sha(raw(['N5',i,off]))
                r=dict(entry=entry,donor=reg['master'],rank='fresh-'+entry,public=g.sha(g.raw(f)),
                   foe=g.math5.FOES.get(g.math5.ids(b)),room=room,enc=enc,pots=b['potions'],rels=rel,
                   extra=[a for a in cards if a not in g.math5.KINDS[:4]],cards=cards)
                m=dict(seed=i,index=j,master=reg['master'],offset=off,slot=k,entry=entry,public=r['public'],
                    room=room,enc=enc,cards=cards,pots=b['potions'],relics=rel)
                a0,_=g.fixed_s5.fixed(f,u)
                keep.append((r,f,m,dict(key=g.key(r),public=r['public'],raw=a0['blocks'])))
    finally:u.close();probe.close()
    g.math5.POT_CODE[g.ATT]=28
    g.math5.SINGLE[28]=g.ATT
    g.check.menu=g.wire6.menu;g.check.project=g.project7;g.check.compare=g.compare7
    with g.prev.worker('b1') as u:
        for r,f,m,a in keep:
            a['six'],_=g.prev.admit(r,f,dict(key=a['key'],domain=dict(blocks=a['raw'])),u)
    g.bind7()
    with g.worker7('b1')as u:
        for r,f,m,a in keep:
            a['seven'],_=g.final_admit(r,f,dict(key=a['key'],blocks=a['six'],passed=not a['six']),u)
    import admission8 as v
    v.bind8()
    rows=[]
    with v.worker8('end8')as u:
        for r,f,m,a in keep:
            bad,q=v.final_admit8(r,f,a,u)
            if bad:
                c['deny.'+bad[0]]+=1;continue
            if q.x[121]:c['life']+=1;continue
            assert v.compare8(q,q.init,u,f) and q.init[124]==0
            rows.append(dict(m,code=list(q.code),state=list(q.init),split=3))
    print(c.most_common(6),len(rows),Counter(r['room']for r in rows),{s:len({r['seed']for r in rows if r['room']==s})for s in ('Normal','Weak')})
    save(f'admission/{tag}.gz',dict(start=start,end=end,rows=rows,counts=c))
if __name__=='__main__':enroll(sys.argv[1],*map(int,sys.argv[2:]))
