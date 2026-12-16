"""Restrict the opt-in protocol to the source act and its native encounter registry."""
from domain7 import *
from rp_native5 import once,fingerprint,compile_native
from rp_pool5 import put5

STAGE="stage7b"
OLDROOT=SIXTH/'stage6a'
PROTOCOL="risk-7-v1"

def extend(s):
    a='    let assay=q["rp5_single"]==true;'
    b='        if q["rp5_no_manual"]==true {'
    old=s[s.index(a):s.index(b)]
    new='''    let risk=q["rp7"]=="risk-7-v1";
    if !q["rp7"].is_null() && (!risk || q["act7"]!=requested_act ||
       (q["act2_standard"]==true)!=(requested_act>1) || !q["rp5_no_manual"].is_boolean()
       || q["rr_last"]==true || q["rp5_single"]==true
       || !matches!(enc.tier,EncounterTier::Elite|EncounterTier::Boss)
       || (requested_act==3 && (rs.awaiting_second_boss() || rs.at_second_boss_point()))) {
        return Err("risk_context");
    }
    let assay=q["rp5_single"]==true;
    if assay || risk {
        if !risk && (''' +old[old.index('if requested_act')+3:old.index(' {\n            return Err("rp5_invalid')]+''') {
            return Err("rp5_invalid_assay_context");
        }
'''
    s=once(s,old,new)
    s=once(s,'            if assay {','            if assay || risk {')
    s=once(s,'    if assay {\n        if root','''    if risk {
        if !rp6.is_null(){root["rp6"]=rp6.clone();}
        root["rp7"]=json!({"roster":driver.environment().diagnostic_enemies(),
            "protocol":"risk-7-v1","no_manual":q["rp5_no_manual"],"key":key,"act":requested_act});
    }
    if assay {
        if root''')
    s=once(s,'spec["domain"]!="fixed-glory-1" || q["rp5_single"]!=true ||',
            'spec["domain"]!="risk-7-v1" || q["rp7"]!="risk-7-v1" ||')
    s=once(s,'q["hp"]!="full" || q["tp8_natural"]==true','q["tp8_natural"]==true')
    s=once(s,'v.run.act!=3 || v.run.phase!="CardReward"','it["act"]!=v.run.act || it["act"]!=q["act7"] || v.run.phase!="CardReward"')
    s=once(s,'"domain":"fixed-glory-1"','"domain":"risk-7-v1"')
    return once(s,'    let requested_act =','''    if !q["rp7"].is_null() && (q["terminal"]==true || q["tp8_natural"]==true) {
        return Err("risk_mix");
    }
    let requested_act =''')

def build(which,v):
    assert which in ('live','proof') and v.startswith('stage7') and v.isalnum()
    gate(3000000000)
    verify_backend()
    prior=read(OLDROOT/'backend.json')[which]
    folder='source' if which=='live' else 'proof-source'
    src=OLDROOT/folder
    assert fingerprint(src)==prior['output']
    root=JOB/v
    root.mkdir(exist_ok=True)
    t=root/folder
    shutil.copytree(src,t)
    for name in ['outer_build.rs','bin/collect.rs']:
        p=t/'src'/name
        s=p.read_text('utf8')
        if name=='outer_build.rs':
            s=extend(s)
        elif which=='proof':
            a='job["outer_query"]["terminal"]==true || job["outer_query"]["rp_glory"]==true'
            s=once(s,a,a+' || job["outer_query"]["rp7"]=="risk-7-v1"')
        else:
            continue
        p.write_bytes(s.encode())
    after=fingerprint(t)
    assert {k for k,h in after['files'].items() if prior['output']['files'].get(k)!=h}<={'src/outer_build.rs','src/bin/collect.rs'}
    name='rep22_act2_proof' if which=='proof' else 'rep_tp8_pool'
    exe=compile_native(t/'Cargo.toml',name,5,JOB/('target-'+which))
    out=root/exe.name
    assert not out.exists() and fingerprint(t)==after
    shutil.copyfile(exe,out)
    print(put5(root/(which+'.json'),dict(binary=pin(out),base=prior['binary'],
        input=prior['output'],output=after,cargo=pin(t/'Cargo.lock'),patch=sha(HERE/'rp_build7.py'))))

def seal(v):
    root=JOB/v
    a,b=[read(root/(k+'.json')) for k in ('live','proof')]
    for x,folder in zip([a,b],['source','proof-source']):
        assert x['output']==fingerprint(root/folder) and x['patch']==sha(HERE/'rp_build7.py')
        open_pin(x['binary'])
    put5(JOB/'stage6a/backend.json',read(OLDROOT/'backend.json'))
    print(put5(root/'backend.json',dict(collector=a['binary'],proof3=b['binary'],live=a,proof=b)))

if __name__=='__main__':
    k,v=sys.argv[1:]
    seal(v) if k=='seal' else build(k,v)
