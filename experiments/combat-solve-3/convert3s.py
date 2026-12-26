"""Read-only regeneration. Matching a body alone is never permission to execute it."""
from transfer3s import *
def verify_source():
    pinned(True)
    assert fixed()==read(Z3s/'plan.json')['extractor']
    assert hashfile(Z3s/'plan.json')==read(Z3s/'first.json')['plan']
    for tag,keys in [('dev',LEARN),('prod',LEARN[5:]+TRANSFER)]:
        refs=read(Z3s/f'ir/{tag}.json')
        assert refs==make(keys)==make(keys[::-1])
        assert len(keys)==len(refs)
        src=build(make(keys))
        assert src.encode()==(Z3s/f'build/{tag}/code.rs').read_bytes()
        print(tag,len(keys),sha(src.encode()))
def convert(k):
    need(k in LEARN or k in TRANSFER,'not audited for external conditions')
    tag='dev' if k in LEARN[:5] else 'prod'
    ir=make(LEARN if tag=='dev'else LEARN[5:]+TRANSFER)
    need(ir==read(Z3s/f'ir/{tag}.json'),'artifact')
    return ir[k],rust({k:ir[k]})
if __name__=='__main__':
    verify_source()
    for k in sys.argv[1:]:
        try:
            row,program=convert(k)
            print(raw(row).decode(),program)
        except Unsupported as e:print('DENY',k,str(e))
