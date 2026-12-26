"""Audit only. Not a Cargo build dependency."""
from ctx4s import *
from origin3s import pinned,LEARN,TRANSFER
from emit3s import rust,make
def programs():
    src=pinned(True)
    ir=make(LEARN[5:]+TRANSFER)
    assert ir==read(Z3s/'ir/prod.json')
    normalize=lambda s:re.sub(r'\s+','',s).replace(',}','}')
    old=rust(ir)
    stored=(LIB/'src/programs.rs').read_text().split('Some(match (c.kind, c.up) {')[1].split('_ =>')[0]
    assert normalize(old)==normalize(stored)
    order=read(Z4s/'export.json')
    assert order['sha']==hashfile(Z3s/'build/prod/code.rs')
    assert read(Z4s/'lock.json')['library']==libs()
    return dict(export=order,game=src['version'],source=hashfile(Z3s/'sources.gz'),parent=BASE4s,
        rules=hashfile(Z3s/'ir/prod.json'),normalized=sha(normalize(old).encode()),
        files={k:v for k,v in src['files'].items()if k.split('/')[-1]in ('hooks.rs','combat_loop.rs','monsters.rs','card_effects.rs')},
        registry={k:v['code']for k,v in ir.items()})
if __name__=='__main__':put4s(D4s/'LINEAGE.json',programs())
