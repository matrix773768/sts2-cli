"""Preserve first-pass receipts. Only unstarted, same-key loader cases with a native opening explanation."""
from entrance import *
import rp_fight as worker
import entrance
def live_binary(name):
    return open_pin(read(B/'witness3.json')['binary']) if name=='witness' else binary(name)
def setup_clean():
    entrance.binary=live_binary
    worker.Z=Z/'recover'
    worker.setup()
def corrected(t,pre):
    assert t['arm']=='natural'
    q,m,x=material(t);first=pre.ask(q)
    worker.slot.write_bytes(packed(q))
    replay=worker.observer.ask(dict(seed=q['seed'],prefix=[],opening_only=True))
    assert first==replay['root']
    a=first['fields'];p=first['entry'];b=first['opening']
    assert sig(a['cards'])==m['ordered'] and sig(sorted(a['cards']))==m['canonical']
    assert a['act']==2 and a['floor']==p['floor']==31 and a['enc']==['KAISER_CRAB_BOSS','Boss',2]
    assert p['deck']==x['public']['deck'] and p['instances']==[f'CardUid({i+1})' for i in range(len(p['deck']))]
    assert (p['hp'],p['max'],p['gold'],p['ascension'])==(64,80,99,10)
    assert p['potions']==[] and p['belt']==2 and p['relics']==[['BurningBlood',None]] and p['native_counters']==[['BurningBlood',None,True]]
    assert b['enemies'] and first['legal'] and b['max_hp']==80 and b['gold']==99 and 0<b['hp']<=80
    # The HP contract applies to the permanent entry. No attempt to undo any startup effect.
    acts=[v for v in replay['first'] if v.startswith('auto ')]
    assert acts and any(any(z[0]=='Imbued' for z in c['enchantments']) for c in p['deck'])
    print(t['unit'],p['hp'],b['hp'],acts,flush=True)
    return q,m,first
def ready():
    setup_clean();worker.validate=corrected
def main():
    safe();pool=read(Z/'dispatch.json');updates={};rows=[];opened=False
    effective=list(pool['refs'])
    for i,p in enumerate(pool['refs']):
        if p['bytes']>5000:continue
        x=load(p)
        if x['status']!='loader' or x['started'] or 'b[\'hp\'],b[\'max_hp\']' not in x['failure']:continue
        t=x['assignment']
        if not opened:
            pool0=worker.ProcessPoolExecutor(1,initializer=ready);opened=True
        ref,status=pool0.submit(worker.run,t).result();ans=load(ref)
        assert ans['assignment']==t
        rows.append(dict(id=t['unit'],old=p,attempt=ref,status=status,initial_cpu=x['cpu_ns']/1e9))
        if status=='FULL':
            effective[i]=ref
            updates[t['unit']]=ref
    if opened:pool0.shutdown()
    print(put(Z/'effective.json',dict(refs=effective,source=pin(Z/'dispatch.json'),n=len(effective),changes=rows,
          full=pool['counts']['FULL']+len(updates),observer=pin(B/'witness3.json'))))
if __name__=='__main__':main()
