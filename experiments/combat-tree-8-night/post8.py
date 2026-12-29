"""Light reporting on completed files only. No new native launch, new panel starts or policy access."""
from night8 import *
TARGETS={'ledger','work','eb','review','post'}
START_HEADROOM=75*10**9
def check_light():
    env=watch()
    assert remain()>0 and env['ac']==1 and env['ram']>=4*10**9 and env['free']>START_HEADROOM,env
    assert (OUT/'freeze.json').exists()and not any((OUT/k).exists()for k in ('hold','closed.json'))
    return env
def receipt(key,v):
    check_light()
    p=OUT/key;rel=p.relative_to(OUT).parts
    assert OUT in p.parents and p.resolve()==p and (rel[0]in TARGETS or
        len(rel)==3 and rel[0]=='reprices'and rel[1]in ('primary','targeted')and rel[2]=='compact.gz')
    assert p.suffix in ('.json','.csv','.gz')and len(v if isinstance(v,bytes)else raw(v))<12*10**6
    write(p,v)
    return digest(p)
def report(key,v):
    check_light()
    p=DOC/key;assert p.parent==DOC and p.suffix in ('.csv','.json','.md')and p.resolve()==p
    data=csvbytes(v)if isinstance(v,list)else v.encode()if isinstance(v,str)else raw(v)
    assert len(data)<8*10**6
    write(p,data)
def score_manifest():
    from plan8 import PIN
    assert digest(PANEL/'manifest.json')==PIN==get('panel-check.json')['manifest']==get('allocation.json')['manifest']
    return read(PANEL/'manifest.json')
def continuity():
    check_light()
    return dict(phase='conditional-targeted',at='2026-12-29T08:38:13+08:00',approx_time=True,first_low=99990962176,
        actions='100 GB guard stopped the Windows job. No retries of released conditions. Only independent readback and light reporting below this line.',
        durable_blocks=len(list((OUT/'reprices/targeted').rglob('b*.gz'))),at_review=now(),snapshot=watch())
if __name__=='__main__':print(receipt('post/stop.json',continuity()))
