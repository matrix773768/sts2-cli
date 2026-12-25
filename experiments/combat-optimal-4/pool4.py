from base import *
import re
def pool():
    src=(CORE/'sts2-core/src/run_room_gen.rs').read_text('utf8')
    assert 'e.room == RoomKind::Monster && !e.weak' in src
    out={}
    for area,kind in [('overgrowth','ACT1'),('underdocks','ACT1_UNDERDOCKS')]:
        table=src.split('const '+kind+': &[GenEnc] = &[')[1].split('\n];')[0]
        ids=re.findall(r'GenEnc \{ id: "(.*?)",\s+room: RoomKind::Monster,\s+weak: false',table)
        defs=(CORE/f'sts2-content/src/encounters/act1_{area}.rs').read_text('utf8')
        rows={y.split('"')[1]:y.split('randomize:')[0] for y in defs.split('EncounterDef {')[1:] if 'tier: EncounterTier::Normal' in y}
        assert set(ids)==set(rows),(area,ids,set(rows))
        for name in ids:out[name]=(area,re.findall(r'MonsterKind::(\w+)',rows[name]))
    return out
if __name__=='__main__':
    data=pool();ids=list(data)
    ids[5],ids[7]=ids[7],ids[5]
    assert ids[7]=='NIBBITS_NORMAL'
    for i,k in enumerate(ids):print(i,k,*data[k])
    if '--init'in sys.argv:
        put(K/'pool.json',data)
        par=X.parent/'combat-optimal-3'
        p=X/'base.py';v=p.read_text('utf8')
        p.write_bytes((v[:v.index('NAMES=')]+'IDS='+repr(ids)+'\n'+v[v.index('ONE='):]).encode())
        for k in ('entry.rs','lab.rs','build.py','host.py','metrics.py','compile.py'):
            s=(par/k).read_text('utf8').replace('OPTIMAL_3','OPTIMAL_4')
            if k=='entry.rs':
                s=re.sub('const N:.*','const N:[&str;'+str(len(ids))+']='+json.dumps(ids)+';',s)
                s=s.replace('seed%8','seed%32').replace('seed/8%32','seed/32%32').replace('seed/512','seed/2048').replace('if seed/256%2==1{edits[a].reverse()}','')
            if k=='host.py':s=s.split("if __name__")[0].replace("seed%8","seed%32").replace("if seed%32==7 else 'Weak'",'')
            (X/k).open('xb').write(s.encode())
