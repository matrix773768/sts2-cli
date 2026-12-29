"""Reconstruct the production overlay in memory. Check the archived material without invoking the compiler."""
from make8 import SRC, H2, ROOT, LOG, HERE, OUT, SIM, DOC, PANEL, read, get, sha, raw, digest, relay, n5source, network
import math8


def source():
    frozen = get('freeze.json')
    start = get('start.json')
    cfg = start['official']
    bindings = read(DOC/'BINDINGS.json')
    assert digest(OUT/'freeze.json') == bindings['policy']
    assert digest(OUT/'allocation.json') == bindings['allocation']
    assert digest(OUT/'review/conclusion.json') == bindings['independent_readback']
    assert frozen['files'] == bindings['freeze']['files']
    for name, signature in frozen['files'].items():
        assert digest(HERE/name) == signature, name
    assert digest(ROOT/'configs/rep-outer-official.json') == start['config'] == frozen['config']
    assert (cfg['id'],cfg['version'],cfg['player'],cfg['ascension'],cfg['save_load']) == ('P2','0.113.0','Ironclad',10,False)
    for key in ('actor','value','collector'):
        assert digest(LOG.parent/cfg[key]['path']) == cfg[key]['sha256'] == bindings['sources'][key]
    inputs = read(ROOT/'docs/combat-a1-eb-panel-1/PANEL.json')['inputs']
    assert digest(PANEL/'manifest.json') == bindings['panel']
    assert digest(PANEL/'closed.json') == start['panel']
    assert start['h2'] == digest(H2/'meta.json')
    assert digest(LOG.parent/read(H2/'meta.json')['binary']['path']) == inputs['h2']
    assert digest(LOG/'combat-optimal-5/run01/build/g3/lab.exe') == inputs['g3']
    assert all(digest(LOG.parent/k)==v for k,v in inputs['assets']['weights'].items())
    assert digest(network()) == frozen['a51'] and math8.inputs() == frozen['asset']
    # The first relay failed to compile. Retain its hash independently of the corrected collect.rs.
    stock = get('native/input.json')
    assert digest(OUT/'native/relay/failed.rs') == stock['overlay']
    assert {f.relative_to(SIM).as_posix():digest(f) for f in SIM.rglob('*') if f.is_file()} == stock['rules']
    local = {f.relative_to(H2/'source').as_posix():f.read_bytes() for f in (H2/'source').rglob('*') if f.is_file()}
    assert {k:sha(v) for k,v in local.items()} == stock['base']
    local['src/bin/collect.rs'] = relay(local['src/bin/collect.rs'].decode('utf8')).encode()
    local['Cargo.toml'] += b'\n[[bin]]\nname="tree8"\npath="src/bin/tree8.rs"\nrequired-features=["rep3-probe"]\n'
    extra = n5source()
    for p in HERE.glob('*.rs'):
        assert p.read_bytes() == (OUT/'native/dune1'/p.name).read_bytes()
        extra[p.name] = p.read_bytes()
    for name, value in extra.items():
        path = 'src/bin/'+name
        assert path not in local
        local[path] = value
    derived = {k:sha(local[k]) for k in sorted(local)}
    assert derived == {p.relative_to(SRC).as_posix():digest(p) for p in SRC.rglob('*') if p.is_file()}
    build = get('native/dune1/build.json')
    assert build['files'] == {k:sha(v) for k,v in extra.items()} | {'model.a51':frozen['a51']}
    assert digest(HERE/'make8.py') == build['build']
    assert digest(OUT/'native/dune1/build.json') == frozen['source']
    for name, binary, pin in [('dune1','tree8','sha'), ('relay2','rep22_act2_1','relay')]:
        b = get(f'native/{name}/build.json')
        assert digest(OUT/b['exe']) == b['sha'] == frozen[pin]
        assert b['base'] == digest(OUT/'native/input.json')
        args = read(H2/'meta.json')['args']
        args[-1] = str(SRC/'Cargo.toml')
        args[-3] = binary
        assert args == b['args']
    print('inputs OK', len(stock['rules']), 'rules',len(stock['base']),'base',
          len(extra),'extra',len(derived),'expanded',sha(raw(derived)))
    print('collect.rs',derived['src/bin/collect.rs'],'Cargo.toml',derived['Cargo.toml'])


if __name__ == '__main__':
    source()
