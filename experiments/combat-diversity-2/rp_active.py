"""Retain the offered DustyTome card ID. No UID or deck index is stored in this field."""
from rp_compile import *
def main():
    safe()
    core=ASSET/'engine-builds/rep12a1-v1/simulation/crates'
    readme=core/'sts2-core/src/runstate.rs'
    assert 'pub dusty_tome_setup_card: Option<CardId>' in readme.read_text('utf8')
    claim=core/'sts2-content/src/relics/shop_event.rs'
    assert 'rs.dusty_tome_setup_card.take()' in claim.read_text('utf8')
    out={};proofs={}
    for title,programs in [('rep22_act2_1',['preflight','retrace','rep22_act2_1']),('witness',['witness']),('rep22_act2_proof',['rep22_act2_proof'])]:
        safe()
        dest=B/('ready-'+title+'.json')
        if not dest.exists():
            p=B/(title+'.json');src=B/read(p)['dir']
            target=B/('active'+str(time.time_ns()))
            shutil.copytree(src,target)
            if title=='witness':
                toml=target/'Cargo.toml';s=toml.read_text();assert s.count(src.as_posix())==2
                toml.write_text(s.replace(src.as_posix(),target.as_posix()))
            env=target/'src/environment.rs';s=env.read_text('utf8')
            a=' && r.dusty_tome_setup_card.is_none()'
            b='if r.dusty_tome_setup_card.is_some(){reject.push("DustyTome");}'
            assert s.count(a)==s.count(b)==1
            s=s.replace(a,'').replace(b,'// DustyTome is an offer-time CardId, not an instance link.')
            key='        if q["mode"]!="direct"{r.master_deck=deck.clone()}'
            assert s.count(key)==1
            s=s.replace(key,'''        if q["mode"]=="other"||q["mode"]=="codes"{
            if q["test"]=="bad_uid"{deck[1].uid=deck[0].uid;}
            assert!(deck.iter().enumerate().all(|(i,c)|c.uid.get()==i as u32+1));
            if q["test"]=="bad_binding"{r.paels_tooth_stored.push(deck[0]);}
            assert!(r.paels_tooth_stored.is_empty());
        }
'''+key)
            s=s.replace('        assert!(p.opening && p.rm.phase()==Phase::Combat);','''        if q["test"]=="again"{assert!(p.rm.phase()==Phase::MapChoice);}
        assert!(p.opening && p.rm.phase()==Phase::Combat);''')
            env.write_text(s,encoding='utf8')
            bins=compile_rs(target,programs,B/('active-'+title))
            print(put(dest,dict(parent=pin(p),dir=target.name,bins=bins,environment=sha(env))),flush=True)
        proofs[title]=pin(dest);out.update(read(dest)['bins'])
    print(put(B/'active.json',dict(proofs=proofs,binaries=out,runstate=pin(readme),claim=pin(claim))))
if __name__=='__main__':main()
