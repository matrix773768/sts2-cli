"""Replay training prefixes only. No historical combat suffix, decision or label is passed to the solver."""
from env2 import *
sys.path.insert(1,str(HOME.parent/'combat-solve-8'))
import gates8 as g
import orjson
J=ROOT/'experiments/m1-rep-12j-hard-learn/first'
def sources():
    p=J/'train-source-policy.json'
    rec=read(J/'train-source-progress.json')
    assert pin(p)==rec['policy'] and read(p)['stage']=='train'
    start,n=read(J/'protocol.json')['train_source']
    assert (start,n)==(4294920000,16000)
    v=g.access.load_dev()
    roles=g.read(LOG/g.access.NIGHT/'roles.gz')
    assert len(roles['do_not_open'])==4864
    deny={str(i) for group in roles.values() for row in group for i in row[2:]}
    seen=set()
    worlds={}
    for j,src in enumerate(rec['sources']):
        f=ASSET/src['path']
        assert f==LOG/f'rep12j-hard-learn/first/sources/train/{start+j*8}.json.gz'
        for i in range(start+j*8,start+j*8+8):
            assert i<start+n
            z=g.identity(i)
            a=set(map(str,[i,z['master'],z['low32']]))
            assert len(a)==3 and not a&seen and not a&deny
            seen.update(a)
            worlds[i]=z['master']
    assert len(worlds)==10240 and len(v)==8192
    return rec['sources'],worlds
def candidates(files,worlds,probe,tally):
    for j,row in enumerate(files):
        b=(ASSET/row['path']).read_bytes()
        assert sha(b)==row['sha256']
        rec=orjson.loads(gzip.decompress(b))
        if j%20==0: guard()
        for w,proof in zip(rec['worlds'],rec['proof'],strict=True):
            i=w['world']
            assert proof['world']==i and i in worlds and w['hash']==proof['hash']
            for k,e in enumerate(w['settled']):
                room=e['room']
                if room not in ('Normal','Weak'):continue
                tally[room]+=1
                deck=[w['cards'][z] for z in e['deck']]
                if any(c['enchantments'] and not g.wide1.sown(c) and (c['kind'],c['enchantments']) not in
                   [('DefendIronclad',[['Nimble',2]]),('StrikeIronclad',[['Spiral',1]])] for c in deck):
                    tally['enchant']+=1
                    continue
                off=e['entry_step']
                # The prefix ends BEFORE the first combat decision.
                f,=probe(seed=i,prefix=w['tape'][:off],init=True)
                b=f['board']
                assert f['enc'][:2]==[e['enc'],room] and b['hp']==e['entry'] and deck==f['deck']
                rel=sorted(dict(b['relics']))
                if set(rel)&{'LizardTail','Wuppy','Pendulum','TuningFork','JossPaper','RedSkull'}:
                    tally['memory']+=1
                    continue
                cards=[c['kind'] for c in deck]
                entry=sha(raw(['train12j',i,off]))
                r=dict(entry=entry,donor=worlds[i],rank='train-'+entry,public=g.sha(g.raw(f)),
                   foe=g.math5.FOES.get(g.math5.ids(b)),room=room,enc=e['enc'],pots=b['potions'],rels=rel,
                   extra=[a for a in cards if a not in g.math5.KINDS[:4]],cards=cards)
                yield r,f,dict(seed=i,master=worlds[i],offset=off,slot=k,entry=entry,public=r['public'],room=room,
                        enc=e['enc'],cards=cards,pots=b['potions'],relics=rel)
def process(tag,start,count):
    guard()
    files,worlds=sources()
    clock=time.perf_counter()
    sub=files[start:start+count]
    tally=Counter()
    probe=g.Probe('g3')
    g.check.project=g.wire6.OLD_PROJECT
    g.check.menu=g.wire6.OLD_MENU
    g.math5.POT_CODE.pop(g.ATT,None)
    g.math5.SINGLE.pop(28,None)
    u=g.fixed_s5.New('b1')
    keep=[]
    try:
        for r,f,m in candidates(sub,worlds,probe,tally):
            a,_=g.fixed_s5.fixed(f,u)
            keep.append((r,f,m,dict(key=g.key(r),public=r['public'],raw=a['blocks'])))
    finally: u.close();probe.close()
    print('restored',len(keep),tally,time.perf_counter()-clock,flush=True)
    g.math5.POT_CODE[g.ATT]=28
    g.math5.SINGLE[28]=g.ATT
    g.check.menu=g.wire6.menu
    g.check.project=g.project7
    g.check.compare=g.compare7
    with g.prev.worker('b1') as u:
        for r,f,m,a in keep:
            a['six'],_=g.prev.admit(r,f,dict(key=a['key'],domain=dict(blocks=a['raw'])),u)
    g.bind7()
    with g.worker7('b1') as u:
        for r,f,m,a in keep:
            a['seven'],_=g.final_admit(r,f,dict(key=a['key'],blocks=a['six'],passed=not a['six']),u)
    import admission8 as v
    v.bind8()
    rows=[]
    with v.worker8('end8') as u:
        for r,f,m,a in keep:
            bad,q=v.final_admit8(r,f,a,u)
            if bad:
                tally['deny.'+bad[0]]+=1
                continue
            if q.x[121]:
                tally['life']+=1
                continue
            assert v.compare8(q,q.init,u,f)
            assert q.init[124]==0
            rows.append(dict(m,code=list(q.code),state=list(q.init)))
    assert len({x['entry'] for x in rows})==len(rows)
    dt=time.perf_counter()-clock
    print('unbounded',len(rows),Counter(x['room'] for x in rows),tally.most_common(8),round(dt,2),flush=True)
    save(f'sources/{tag}.gz',dict(start=start,files=sub,counts=tally,elapsed=dt,rows=rows))
if __name__=='__main__':process(sys.argv[1],*map(int,sys.argv[2:]))
