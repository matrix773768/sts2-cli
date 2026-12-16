"""Only the opt-in assay accepts fixed-glory-1. Build separate collector and proof binaries."""
from domain6 import *
from rp_native5 import assay,trace,fingerprint,once,compile_native
from rp_pool5 import put5

STAGE="stage6a"
PRIOR_STAGE=FIFTH/"stage5a"
INSPECT=r'''
        if job["rp6_preflight"].is_object() {
            let checked=spire_engine::outer_build::prepare(d,&job["rp6_preflight"],&[])
                .map(|(_,_,root)|root)
                .unwrap_or_else(|e|json!({"rejected":e}));
            report.push(json!({"rp6":checked,"search_log":[]}));
            continue;
        }
'''

def inject(code,which):
    body=assay(code,which)
    a='    let original=driver.environment();'
    body=once(body,a,'    let (driver,frame,rp6)=rp6_draft(driver,frame,q)?;\n'+a)
    body=once(body,'frame.view().run.phase!="MapChoice" || rs.awaiting_second_boss()',
              '(rp6.is_null() && frame.view().run.phase!="MapChoice") || rs.awaiting_second_boss()')
    a='        root["rp5"]=json!'
    body=once(body,a,'        if !rp6.is_null(){root["rp6"]=rp6;}\n'+a)
    return body+'\n'+(HERE/'rp_draft6.rs').read_text('utf8')

def build(which,version):
    assert which in ('live','proof') and version.startswith('stage6') and version.isalnum()
    gate(1900000000)
    verify_backend()
    spec=sealed()
    for f in spec[which]["files"]+[spec[which]["binary"],spec[which]["cargo"]]:
        open_pin(f)
    root=JOB/version
    root.mkdir(exist_ok=True)
    folder='source' if which=='live' else 'proof-source'
    source=SECOND/'stage2'/folder
    tree=root/folder
    shutil.copytree(source,tree)
    ref=read(PRIOR_STAGE/'backend.json')[which]
    assert fingerprint(source)==ref['input'] and fingerprint(PRIOR_STAGE/folder)==ref['output']
    def patch(name,fn):
        p=tree/'src'/name
        p.write_bytes(fn((source/'src'/name).read_text('utf8')).encode())
    patch('outer_build.rs',lambda c:inject(c,which))
    if which=='proof':
        a='        if let Some(tape)=job["outer_inspect"].as_array() {'
        patch('bin/collect.rs',lambda c:once(once(c,'job["act2_replay"].as_array().unwrap())}).collect();',
            'job["act2_replay"].as_array().unwrap(),job["rp5_trace"]==true)}).collect();'),a,INSPECT+a))
        patch('bin/act2_evidence.rs',trace)
    after=fingerprint(tree)
    assert {k for k,h in after['files'].items() if ref['output']['files'].get(k)!=h}<={
        'src/outer_build.rs','src/bin/collect.rs'}
    name='rep22_act2_proof' if which=='proof' else 'rep_tp8_pool'
    exe=compile_native(tree/'Cargo.toml',name,5,JOB/('target-'+which))
    out=root/exe.name
    assert not out.exists() and fingerprint(tree)==after
    shutil.copyfile(exe,out)
    print(put5(root/(which+'.json'),dict(binary=pin(out),base=spec[which]['binary'],
        input=ref['input'],output=after,cargo=pin(tree/'Cargo.lock'),patch=sha(HERE/'rp_draft6.rs'))))

def publish(version):
    root=JOB/version
    a,b=[read(root/(k+'.json')) for k in ('live','proof')]
    for x,folder in zip([a,b],['source','proof-source']):
        assert x['output']==fingerprint(root/folder) and x['patch']==sha(HERE/'rp_draft6.rs')
        open_pin(x['binary'])
    old_spec=read(PRIOR_STAGE/'backend.json')
    for key in ('collector','proof3'):
        open_pin(old_spec[key])
    if not (JOB/'stage5a/backend.json').exists():
        put5(JOB/'stage5a/backend.json',old_spec)
    print(put5(root/'backend.json',dict(collector=a['binary'],proof3=b['binary'],live=a,proof=b)))

if __name__=='__main__':
    k,v=sys.argv[1:]
    if k=='seal':
        publish(v)
    else:
        build(k,v)
